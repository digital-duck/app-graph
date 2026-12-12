import { API_URL } from '../src/http';
import { CONTACT_KINDS, createContact, deleteContact, getContact, listContactTags, listContacts, updateContact } from '../src/contactsApi';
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

test('the kinds are the two of the server, in order', () => {
  expect(CONTACT_KINDS).toEqual(['person', 'organisation']);
});

test('the calls use the URLs, methods and bodies of the server, with the bearer token', async () => {
  const input = { name: 'N', kind: 'person' as const, organisation: '', job_title: '', notes: '', details: [{ kind: 'phone' as const, label: '', value: '123' }], tags: ['x'], project_id: 3 };
  await listContacts();
  await listContactTags();
  await getContact(5);
  await createContact(input);
  await updateContact(5, { name: 'New', tags: [] });
  await deleteContact(5);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/contacts', undefined],
    ['GET', '/contacts/tags', undefined],
    ['GET', '/contacts/5', undefined],
    ['POST', '/contacts', JSON.stringify(input)],
    ['PATCH', '/contacts/5', JSON.stringify({ name: 'New', tags: [] })],
    ['DELETE', '/contacts/5', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('listContacts sends only the query fields that are set', async () => {
  await listContacts({ q: '  rust ', kind: 'organisation', tag: 'ideas', project_id: 3, limit: 20, offset: 40 });
  const url = new URL(calls[0].url);
  expect(Object.fromEntries(url.searchParams)).toEqual({ q: 'rust', kind: 'organisation', tag: 'ideas', project_id: '3', limit: '20', offset: '40' });
});

test('a blank search and personal false are left out, personal true is sent', async () => {
  await listContacts({ q: '   ', personal: false });
  expect(new URL(calls[0].url).search).toBe('');
  await listContacts({ personal: true });
  expect(new URL(calls[1].url).search).toBe('?personal=true');
});

test('listContacts returns the page', async () => {
  reply = ok({ total: 1, items: [{ id: 1, name: 'a' }] });
  expect(await listContacts()).toEqual({ total: 1, items: [{ id: 1, name: 'a' }] });
});

test('a failure carries the status and the detail', async () => {
  reply = fail(403, { detail: 'Only its author may change this contact' });
  await expect(updateContact(5, { name: 'x' })).rejects.toMatchObject({ status: 403, detail: 'Only its author may change this contact' });
});
