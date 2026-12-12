import { API_URL, ApiError, HTTPS_REQUIRED, request, setUnauthorizedHandler } from '../src/http';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown, status = 200) => () => Promise.resolve({ ok: true, status, json: async () => body });
const fail = (status: number, body: unknown) => () =>
  Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok({});
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});
const header = (name: string) => (calls[0].init.headers as Record<string, string>)[name];

beforeEach(() => setUnauthorizedHandler(null));

test('a signed-in call sends the bearer token and a JSON body', async () => {
  await request('/tasks', { method: 'POST', body: { title: 'milk' } });
  expect(calls[0].url).toBe(`${API_URL}/tasks`);
  expect(calls[0].init.method).toBe('POST');
  expect(calls[0].init.body).toBe('{"title":"milk"}');
  expect(header('Authorization')).toBe('Bearer tok');
  expect(header('Content-Type')).toBe('application/json');
});

test('signedIn false sends no token', async () => {
  await request('/auth/login', { method: 'POST', body: {}, signedIn: false });
  expect(header('Authorization')).toBeUndefined();
});

test('a 401 on a signed-in call runs the unauthorized hook and still throws', async () => {
  const hook = jest.fn();
  setUnauthorizedHandler(hook);
  reply = fail(401, { detail: 'Not authenticated' });
  await expect(request('/tasks')).rejects.toMatchObject({ status: 401, detail: 'Not authenticated' });
  expect(hook).toHaveBeenCalledTimes(1);
});

test('a 401 with signedIn false does not run the hook and carries the server message', async () => {
  const hook = jest.fn();
  setUnauthorizedHandler(hook);
  reply = fail(401, { detail: 'Wrong email or password' });
  await expect(request('/auth/login', { signedIn: false })).rejects.toMatchObject({ detail: 'Wrong email or password' });
  expect(hook).not.toHaveBeenCalled();
});

test('a request the server cannot parse reports its messages', async () => {
  reply = fail(422, { detail: [{ msg: 'title must not be empty' }, { msg: 'too long' }] });
  await expect(request('/tasks', { method: 'POST', body: {} })).rejects.toMatchObject({ detail: 'title must not be empty; too long', status: 422 });
});

test('an answer without a message says the status', async () => {
  reply = fail(500, {});
  await expect(request('/tasks')).rejects.toMatchObject({ detail: 'Server returned 500', status: 500 });
});

test('an unreachable server names the action and the address tried', async () => {
  reply = () => Promise.reject(new Error('Network request failed'));
  const err = await request('/tasks?personal=true').catch((e) => e);
  expect(err).toBeInstanceOf(ApiError);
  expect(err.status).toBeUndefined();
  expect(err.message).toBe(`GET ${API_URL}/tasks?personal=true failed: Network request failed`);
});

test('errors never contain the token or the password', async () => {
  reply = fail(401, { detail: 'Wrong email or password' });
  const err = await request('/auth/login', { method: 'POST', body: { email: 'a@b.co', password: 'secret12' }, signedIn: false }).catch((e) => e);
  expect(err.message).not.toContain('secret12');
  reply = fail(500, {});
  const err2 = await request('/tasks').catch((e) => e);
  expect(err2.message).not.toContain('tok');
});

const setDev = (value: boolean) => void ((globalThis as unknown as { __DEV__: boolean }).__DEV__ = value);

describe('release builds', () => {
  const dev = __DEV__;
  afterEach(() => setDev(dev));

  test('refuse a plain HTTP address before sending anything', async () => {
    setDev(false);
    await expect(request('/tasks')).rejects.toThrow(HTTPS_REQUIRED);
    expect(calls).toHaveLength(0);
  });
});
