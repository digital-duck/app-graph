import { API_URL } from '../src/http';
import {
  PROJECT_STATUSES, PROJECT_STATUS_NAMES, ROLES, ROLE_NAMES, createProject, deleteProject, getProject, listProjectProgress,
  listProjects, updateProject,
} from '../src/projectsApi';
import * as storage from '../src/storage';

jest.mock('../src/storage');

const calls: { url: string; init: RequestInit }[] = [];
let reply: () => Promise<unknown>;
const ok = (body: unknown, status = 200) => () => Promise.resolve({ ok: true, status, json: async () => body });
const fail = (status: number, body: unknown) => () => Promise.resolve({ ok: false, status, json: async () => body });

beforeEach(() => {
  calls.length = 0;
  jest.mocked(storage.getToken).mockReturnValue('tok');
  reply = ok({});
  globalThis.fetch = jest.fn((url: string, init: RequestInit) => {
    calls.push({ url, init });
    return reply();
  }) as unknown as typeof fetch;
});

const input = { name: 'Alpha', description: 'first', status: 'active' as const, start_date: null, due_date: '2026-12-31' };

test('names for statuses and roles are the web app\'s', () => {
  expect(PROJECT_STATUSES).toEqual(['planned', 'active', 'on_hold', 'done', 'archived']);
  expect(PROJECT_STATUSES.map((s) => PROJECT_STATUS_NAMES[s])).toEqual(['Planned', 'Active', 'On hold', 'Done', 'Archived']);
  expect(ROLES).toEqual(['owner', 'manager', 'member', 'viewer']);
  expect(ROLES.map((r) => ROLE_NAMES[r])).toEqual(['Owner', 'Manager', 'Member', 'Viewer']);
});

test('the project calls use the URLs, methods and bodies of the server, with the bearer token', async () => {
  reply = ok([]);
  await listProjects();
  await getProject(3);
  await createProject(input);
  await updateProject(3, input);
  await deleteProject(3);
  expect(calls.map((c) => [c.init.method, c.url.slice(API_URL.length), c.init.body])).toEqual([
    ['GET', '/projects', undefined],
    ['GET', '/projects/3', undefined],
    ['POST', '/projects', JSON.stringify(input)],
    ['PUT', '/projects/3', JSON.stringify(input)],
    ['DELETE', '/projects/3', undefined],
  ]);
  expect((calls[0].init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
});

test('progress is asked for with the phone\'s own date', async () => {
  reply = ok([]);
  await listProjectProgress();
  expect(calls[0].url).toMatch(new RegExp(`^${API_URL}/reports/projects\\?today=\\d{4}-\\d{2}-\\d{2}$`));
});

test('errors carry the status and the server message', async () => {
  reply = fail(404, { detail: 'Project not found' });
  await expect(getProject(9)).rejects.toMatchObject({ status: 404, detail: 'Project not found' });
  reply = fail(403, { detail: 'Not allowed' });
  await expect(updateProject(1, input)).rejects.toMatchObject({ status: 403, detail: 'Not allowed' });
});
