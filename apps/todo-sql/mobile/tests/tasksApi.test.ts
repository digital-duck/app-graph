import { API_URL } from '../src/http';
import * as storage from '../src/storage';
import { Task, createPersonalTask, deletePersonalTask, listPersonalTasks, setTaskStatus } from '../src/tasksApi';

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

const task = (id: number, status: Task['status']): Task =>
  ({ id, project_id: null, title: `t${id}`, description: '', status, priority: 2, due_date: null });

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
  expect(header('Authorization')).toBe('Bearer tok');
});

test('lists unfinished tasks before done ones, keeping the server order within each', async () => {
  reply = ok([task(1, 'done'), task(2, 'backlog'), task(3, 'done'), task(4, 'in_progress')]);
  expect((await listPersonalTasks()).map((t) => t.id)).toEqual([2, 4, 1, 3]);
});

test('a rejected add reports the server messages', async () => {
  reply = fail(422, { detail: [{ msg: 'title must not be empty' }] });
  await expect(createPersonalTask(' ')).rejects.toMatchObject({ detail: 'title must not be empty', status: 422 });
});
