import {
  API_URL, ApiError, HTTPS_REQUIRED, Task, createPersonalTask, deletePersonalTask, listPersonalTasks, login,
  setTaskStatus, setUnauthorizedHandler,
} from '../src/api';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown, status = 200) => () => Promise.resolve({ ok: true, status, json: async () => body });
const fail = (status: number, body: unknown) => () =>
  Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  setUnauthorizedHandler(null);
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok({});
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

const task = (id: number, status: Task['status']): Task =>
  ({ id, project_id: null, title: `t${id}`, description: '', status, priority: 2, due_date: null });
const header = (name: string) => (calls[0].init.headers as Record<string, string>)[name];

test('login posts the credentials without a token and returns the access token', async () => {
  reply = ok({ access_token: 'new', token_type: 'bearer' });
  expect(await login('a@b.co', 'secret12')).toBe('new');
  expect(calls[0].url).toBe(`${API_URL}/auth/login`);
  expect(calls[0].init.method).toBe('POST');
  expect(calls[0].init.body).toBe('{"email":"a@b.co","password":"secret12"}');
  expect(header('Authorization')).toBeUndefined();
});

test('every other call sends the bearer token', async () => {
  reply = ok([]);
  await listPersonalTasks();
  expect(header('Authorization')).toBe('Bearer tok');
});

test('the task calls use the URLs, methods and bodies of the server', async () => {
  reply = ok(task(1, 'backlog'));
  await listPersonalTasks().catch(() => undefined);
  await createPersonalTask('milk');
  await setTaskStatus(3, 'done');
  await deletePersonalTask(3);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/tasks?personal=true&assigned_to_me=false', undefined],
    ['POST', '/tasks', '{"title":"milk"}'],
    ['PATCH', '/tasks/3', '{"status":"done"}'],
    ['DELETE', '/tasks/3', undefined],
  ]);
});

test('lists unfinished tasks before done ones, keeping the server order within each', async () => {
  reply = ok([task(1, 'done'), task(2, 'backlog'), task(3, 'done'), task(4, 'in_progress')]);
  expect((await listPersonalTasks()).map((t) => t.id)).toEqual([2, 4, 1, 3]);
});

test('a 401 on a signed-in call runs the unauthorized hook and still throws', async () => {
  const hook = jest.fn();
  setUnauthorizedHandler(hook);
  reply = fail(401, { detail: 'Not authenticated' });
  await expect(listPersonalTasks()).rejects.toMatchObject({ status: 401, detail: 'Not authenticated' });
  expect(hook).toHaveBeenCalledTimes(1);
});

test('wrong credentials (401 on login) do not run the hook and carry the server message', async () => {
  const hook = jest.fn();
  setUnauthorizedHandler(hook);
  reply = fail(401, { detail: 'Wrong email or password' });
  await expect(login('a@b.co', 'nope')).rejects.toMatchObject({ detail: 'Wrong email or password' });
  expect(hook).not.toHaveBeenCalled();
});

test('a request the server cannot parse reports its messages', async () => {
  reply = fail(422, { detail: [{ msg: 'title must not be empty' }, { msg: 'too long' }] });
  await expect(createPersonalTask(' ')).rejects.toMatchObject({ detail: 'title must not be empty; too long', status: 422 });
});

test('an unreachable server names the action and the address tried', async () => {
  reply = () => Promise.reject(new Error('Network request failed'));
  const err = await listPersonalTasks().catch((e) => e);
  expect(err).toBeInstanceOf(ApiError);
  expect(err.status).toBeUndefined();
  expect(err.message).toBe(`GET ${API_URL}/tasks?personal=true&assigned_to_me=false failed: Network request failed`);
});

test('errors never contain the token or the password', async () => {
  reply = fail(401, { detail: 'Wrong email or password' });
  const err = await login('a@b.co', 'secret12').catch((e) => e);
  expect(err.message).not.toContain('secret12');
  reply = fail(500, {});
  const err2 = await listPersonalTasks().catch((e) => e);
  expect(err2.message).not.toContain('tok');
});

const setDev = (value: boolean) => void ((globalThis as unknown as { __DEV__: boolean }).__DEV__ = value);

describe('release builds', () => {
  const dev = __DEV__;
  afterEach(() => setDev(dev));

  test('refuse a plain HTTP address before sending anything', async () => {
    setDev(false);
    await expect(listPersonalTasks()).rejects.toThrow(HTTPS_REQUIRED);
    expect(calls).toHaveLength(0);
  });
});
