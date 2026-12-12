import { API_URL } from '../src/http';
import * as storage from '../src/storage';
import { Task, createPersonalTask, deletePersonalTask, getPersonalTask, listPersonalTasks, setTaskStatus, updateTask, moveTaskToProject } from '../src/tasksApi';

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

test('the personal list sends the search text (trimmed) and status only when given', async () => {
  reply = ok([]);
  await listPersonalTasks();
  expect(calls[0].url).toBe(`${API_URL}/tasks?personal=true&assigned_to_me=false`);
  await listPersonalTasks({ q: '  milk ', status: 'in_progress' });
  expect(calls[1].url).toBe(`${API_URL}/tasks?personal=true&assigned_to_me=false&q=milk&status=in_progress`);
  await listPersonalTasks({ q: '   ' });
  expect(calls[2].url).toBe(`${API_URL}/tasks?personal=true&assigned_to_me=false`);
});

test('updateTask patches exactly the given fields and can clear the due date', async () => {
  reply = ok(task(4, 'in_progress'));
  await updateTask(4, { title: 'New', due_date: null });
  expect(calls[0].url).toBe(`${API_URL}/tasks/4`);
  expect(calls[0].init.method).toBe('PATCH');
  expect(calls[0].init.body).toBe('{"title":"New","due_date":null}');
});

test('updateTask surfaces 404 and 422 as errors with the status and the server message', async () => {
  reply = fail(404, { detail: 'Task not found' });
  await expect(updateTask(9, { title: 'x' })).rejects.toMatchObject({ status: 404, detail: 'Task not found' });
  reply = fail(422, { detail: [{ msg: 'String should have at most 200 characters' }] });
  await expect(updateTask(9, { title: 'x' })).rejects.toMatchObject({ status: 422, detail: 'String should have at most 200 characters' });
});

test('getPersonalTask finds a task by id in the personal list, or returns null', async () => {
  reply = ok([task(1, 'backlog'), task(2, 'done')]);
  expect(await getPersonalTask(2)).toMatchObject({ id: 2, status: 'done' });
  expect(await getPersonalTask(9)).toBeNull();
  expect(calls[0].url).toBe(`${API_URL}/tasks?personal=true&assigned_to_me=false`);
});

test('moveTaskToProject patches exactly the project id', async () => {
  reply = ok({ ...task(4, 'backlog'), project_id: 7 });
  const moved = await moveTaskToProject(4, 7);
  expect(calls[0].init.method).toBe('PATCH');
  expect(calls[0].url).toMatch(/\/tasks\/4$/);
  expect(calls[0].init.body).toBe(JSON.stringify({ project_id: 7 }));
  expect(moved.project_id).toBe(7);
});

test('moveTaskToProject surfaces a refusal with the status and the server message', async () => {
  reply = fail(403, { detail: 'Your role (viewer) does not allow this' });
  await expect(moveTaskToProject(4, 7)).rejects.toMatchObject({ status: 403, detail: 'Your role (viewer) does not allow this' });
});
