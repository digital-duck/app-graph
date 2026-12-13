import { API_URL } from '../src/http';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const { linkContact, unlinkContact, listLinks } = jest.requireActual('../src/linksApi') as typeof import('../src/linksApi');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown) => () => Promise.resolve({ ok: true, status: 200, json: async () => body });
const fail = (status: number, body: unknown) => () => Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok({ can_link: true, items: [], candidates: [] });
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

const task = { type: 'task' as const, projectId: 3, taskId: 9 };
const note = { type: 'note' as const, noteId: 5 };

test('the calls for a project task use its contact-link URLs, with the bearer token', async () => {
  await listLinks(task);
  await linkContact(task, 7);
  await unlinkContact(task, 12);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/projects/3/tasks/9/contacts', undefined],
    ['POST', '/projects/3/tasks/9/contacts', JSON.stringify({ contact_id: 7 })],
    ['DELETE', '/projects/3/tasks/9/contacts/12', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('the calls for a note use the note contact-link URLs', async () => {
  await listLinks(note);
  await linkContact(note, 7);
  await unlinkContact(note, 4);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length)])).toEqual([
    ['GET', '/notes/5/contacts'],
    ['POST', '/notes/5/contacts'],
    ['DELETE', '/notes/5/contacts/4'],
  ]);
});

test('listLinks returns the parsed list and linkContact the updated list', async () => {
  reply = ok({ can_link: false, items: [{ id: 1, name: 'Ada' }], candidates: [] });
  expect(await listLinks(note)).toEqual({ can_link: false, items: [{ id: 1, name: 'Ada' }], candidates: [] });
  reply = ok({ can_link: true, items: [{ id: 2, name: 'Bo' }], candidates: [] });
  expect((await linkContact(note, 2)).items).toEqual([{ id: 2, name: 'Bo' }]);
});

test('a failure carries the status and the detail', async () => {
  reply = fail(403, { detail: 'Only writers can link' });
  await expect(linkContact(task, 1)).rejects.toMatchObject({ status: 403, detail: 'Only writers can link' });
});
