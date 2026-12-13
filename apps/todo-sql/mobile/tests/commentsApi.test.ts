import { API_URL } from '../src/http';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const { addComment, deleteComment, listComments } = jest.requireActual('../src/commentsApi') as typeof import('../src/commentsApi');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown) => () => Promise.resolve({ ok: true, status: 200, json: async () => body });
const fail = (status: number, body: unknown) => () => Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok({ can_write: true, items: [] });
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

const task = { type: 'task' as const, projectId: 3, taskId: 9 };
const note = { type: 'note' as const, noteId: 5 };

test('the calls for a project task use its comment URLs, with the bearer token', async () => {
  await listComments(task);
  await addComment(task, 'Looks good');
  await deleteComment(task, 12);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/projects/3/tasks/9/comments', undefined],
    ['POST', '/projects/3/tasks/9/comments', JSON.stringify({ body: 'Looks good' })],
    ['DELETE', '/projects/3/tasks/9/comments/12', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('the calls for a note use the note comment URLs', async () => {
  await listComments(note);
  await addComment(note, 'Thanks');
  await deleteComment(note, 4);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length)])).toEqual([
    ['GET', '/notes/5/comments'],
    ['POST', '/notes/5/comments'],
    ['DELETE', '/notes/5/comments/4'],
  ]);
});

test('listComments returns the parsed list and addComment the created comment', async () => {
  reply = ok({ can_write: false, items: [{ id: 1, body: 'a' }] });
  expect(await listComments(note)).toEqual({ can_write: false, items: [{ id: 1, body: 'a' }] });
  reply = ok({ id: 2, body: 'b' });
  expect(await addComment(note, 'b')).toEqual({ id: 2, body: 'b' });
});

test('a failure carries the status and the detail', async () => {
  reply = fail(403, { detail: 'Viewers cannot comment' });
  await expect(addComment(task, 'x')).rejects.toMatchObject({ status: 403, detail: 'Viewers cannot comment' });
});
