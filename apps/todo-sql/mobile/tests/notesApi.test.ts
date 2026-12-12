import { API_URL } from '../src/http';
import { NOTE_KINDS, createNote, deleteNote, getNote, listNoteTags, listNotes, updateNote } from '../src/notesApi';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown) => () => Promise.resolve({ ok: true, status: 200, json: async () => body });
const fail = (status: number, body: unknown) => () => Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok({ total: 0, items: [] });
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

test('the kinds are the five of the server, in order', () => {
  expect(NOTE_KINDS).toEqual(['note', 'article', 'video', 'book', 'link']);
});

test('the calls use the URLs, methods and bodies of the server, with the bearer token', async () => {
  const input = { title: 'T', kind: 'book' as const, body: '', url: null, author: 'A', tags: ['x'], project_id: 3 };
  await listNotes();
  await listNoteTags();
  await getNote(5);
  await createNote(input);
  await updateNote(5, { url: null, title: 'New' });
  await deleteNote(5);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/notes', undefined],
    ['GET', '/notes/tags', undefined],
    ['GET', '/notes/5', undefined],
    ['POST', '/notes', JSON.stringify(input)],
    ['PATCH', '/notes/5', JSON.stringify({ url: null, title: 'New' })],
    ['DELETE', '/notes/5', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('listNotes sends only the query fields that are set', async () => {
  await listNotes({ q: '  rust ', kind: 'book', tag: 'ideas', project_id: 3, limit: 20, offset: 40 });
  const url = new URL(calls[0].url);
  expect(Object.fromEntries(url.searchParams)).toEqual({ q: 'rust', kind: 'book', tag: 'ideas', project_id: '3', limit: '20', offset: '40' });
});

test('a blank search and personal false are left out, personal true is sent', async () => {
  await listNotes({ q: '   ', personal: false });
  expect(new URL(calls[0].url).search).toBe('');
  await listNotes({ personal: true });
  expect(new URL(calls[1].url).search).toBe('?personal=true');
});

test('listNotes returns the page', async () => {
  reply = ok({ total: 1, items: [{ id: 1, title: 'a' }] });
  expect(await listNotes()).toEqual({ total: 1, items: [{ id: 1, title: 'a' }] });
});

test('a failure carries the status and the detail', async () => {
  reply = fail(403, { detail: 'Only its author may change this note' });
  await expect(updateNote(5, { title: 'x' })).rejects.toMatchObject({ status: 403, detail: 'Only its author may change this note' });
});
