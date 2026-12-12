import { API_URL } from '../src/http';
import { createProjectTask, deleteProjectTask, getProjectTask, listProjectTasks, updateProjectTask } from '../src/projectTasksApi';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown) => () => Promise.resolve({ ok: true, status: 200, json: async () => body });
const fail = (status: number, body: unknown) => () => Promise.resolve({ ok: false, status, json: async () => body });
const task = (id: number, status: string) => ({ id, project_id: 3, title: `t${id}`, description: '', status, priority: 2, due_date: null,
  assignee_id: null, assignee_email: null, milestone_id: null, tags: [], blocked: false });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok([]);
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

test('the calls use the URLs, methods and bodies of the server, with the bearer token', async () => {
  const input = { title: 'T', description: '', status: 'backlog' as const, priority: 2, due_date: null, assignee_id: 5, milestone_id: null, tags: ['a'] };
  await listProjectTasks(3);
  await createProjectTask(3, input);
  await updateProjectTask(3, 9, { assignee_id: null, due_date: null, title: 'New' });
  await deleteProjectTask(3, 9);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/projects/3/tasks', undefined],
    ['POST', '/projects/3/tasks', JSON.stringify(input)],
    ['PATCH', '/projects/3/tasks/9', JSON.stringify({ assignee_id: null, due_date: null, title: 'New' })],
    ['DELETE', '/projects/3/tasks/9', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('"mine" asks for the tasks assigned to the signed-in user in that project', async () => {
  await listProjectTasks(3, { mine: true });
  expect(calls[0].url.slice(API_URL.length)).toBe('/tasks?assigned_to_me=true&project_id=3');
});

test('unfinished tasks come first, keeping the server order within each group', async () => {
  reply = ok([task(1, 'done'), task(2, 'backlog'), task(3, 'done'), task(4, 'in_progress')]);
  expect((await listProjectTasks(3)).map((t) => t.id)).toEqual([2, 4, 1, 3]);
});

test('getProjectTask finds a task by id, or returns null', async () => {
  reply = ok([task(1, 'backlog'), task(2, 'done')]);
  expect((await getProjectTask(3, 2))?.id).toBe(2);
  expect(await getProjectTask(3, 99)).toBeNull();
});

test('errors carry the status and the server message', async () => {
  reply = fail(403, { detail: 'Your role (viewer) does not allow this' });
  await expect(updateProjectTask(3, 9, { title: 'x' })).rejects.toMatchObject({ status: 403, detail: 'Your role (viewer) does not allow this' });
});
