import { API_URL } from '../src/http';
import * as storage from '../src/storage';
import { login } from '../src/authApi';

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

test('login posts the credentials without a token and returns the access token', async () => {
  reply = ok({ access_token: 'new', token_type: 'bearer' });
  expect(await login('a@b.co', 'secret12')).toBe('new');
  expect(calls[0].url).toBe(`${API_URL}/auth/login`);
  expect(calls[0].init.method).toBe('POST');
  expect(calls[0].init.body).toBe('{"email":"a@b.co","password":"secret12"}');
  expect(header('Authorization')).toBeUndefined();
});

test('wrong credentials carry the server message', async () => {
  reply = fail(401, { detail: 'Wrong email or password' });
  await expect(login('a@b.co', 'nope')).rejects.toMatchObject({ detail: 'Wrong email or password', status: 401 });
});
