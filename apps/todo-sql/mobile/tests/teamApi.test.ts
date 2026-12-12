import { API_URL } from '../src/http';
import {
  addMember, createMilestone, deleteMilestone, listMembers, listMilestones, removeMember, setMemberRole, updateMilestone,
} from '../src/teamApi';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown) => () => Promise.resolve({ ok: true, status: 200, json: async () => body });
const fail = (status: number, body: unknown) => () => Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok([]);
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

test('the member and milestone calls use the URLs, methods and bodies of the server, with the bearer token', async () => {
  const input = { name: 'Beta', due_date: '2026-12-31' };
  await listMembers(3);
  await addMember(3, 'a@example.com', 'viewer');
  await setMemberRole(3, 9, 'manager');
  await removeMember(3, 9);
  await listMilestones(3);
  await createMilestone(3, input);
  await updateMilestone(3, 5, input);
  await deleteMilestone(3, 5);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/projects/3/members', undefined],
    ['POST', '/projects/3/members', JSON.stringify({ email: 'a@example.com', role: 'viewer' })],
    ['PUT', '/projects/3/members/9', JSON.stringify({ role: 'manager' })],
    ['DELETE', '/projects/3/members/9', undefined],
    ['GET', '/projects/3/milestones', undefined],
    ['POST', '/projects/3/milestones', JSON.stringify(input)],
    ['PUT', '/projects/3/milestones/5', JSON.stringify(input)],
    ['DELETE', '/projects/3/milestones/5', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('errors carry the status and the server message', async () => {
  reply = fail(404, { detail: 'User not found' });
  await expect(addMember(3, 'x@example.com', 'member')).rejects.toMatchObject({ status: 404, detail: 'User not found' });
});
