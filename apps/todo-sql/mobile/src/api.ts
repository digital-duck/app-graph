// Client for the todo-sql backend: bearer token on every call, one error type, one hook for a rejected token.
import Constants from 'expo-constants';

import { getToken } from './storage';

export type TaskStatus = 'backlog' | 'in_progress' | 'done';
export type Task = {
  id: number;
  project_id: number | null;
  title: string;
  description: string;
  status: TaskStatus;
  priority: number;
  due_date: string | null;
};

/** `detail` is the server's own message (or the network failure); `status` is absent when the server was unreachable. */
export class ApiError extends Error {
  constructor(message: string, readonly detail: string, readonly status?: number) {
    super(message);
  }
}

// A phone's "localhost" is the phone itself. In development Expo knows the address it loaded the app from
// (this computer), so use that host with the backend's port. EXPO_PUBLIC_API_URL overrides it.
const devHost = Constants.expoConfig?.hostUri?.split(':')[0] ?? 'localhost';
export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? `http://${devHost}:8000`).replace(/\/+$/, '');

export const HTTPS_REQUIRED = 'Release builds need an https:// server address; set EXPO_PUBLIC_API_URL.';

let unauthorizedHook: (() => void) | null = null;
/** Called when the server answers 401 to a signed-in request (an expired or rejected token). */
export const setUnauthorizedHandler = (hook: (() => void) | null): void => {
  unauthorizedHook = hook;
};

// FastAPI sends {"detail": "text"}, or a list of {"msg": ...} for a request it could not parse.
async function detailOf(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === 'string') return body.detail;
    if (Array.isArray(body?.detail)) return body.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join('; ');
  } catch {
    // not JSON; fall through
  }
  return `Server returned ${res.status}`;
}

type Options = { method?: string; body?: unknown; signedIn?: boolean };

async function request(path: string, { method = 'GET', body, signedIn = true }: Options = {}): Promise<Response> {
  if (!__DEV__ && !API_URL.startsWith('https://')) throw new ApiError(HTTPS_REQUIRED, HTTPS_REQUIRED);
  const where = `${method} ${API_URL}${path}`;
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = getToken();
  if (signedIn && token) headers.Authorization = `Bearer ${token}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (e) {
    const reason = e instanceof Error ? e.message : String(e);
    throw new ApiError(`${where} failed: ${reason}`, reason);
  } finally {
    clearTimeout(timer);
  }
  if (!res.ok) {
    const detail = await detailOf(res);
    if (res.status === 401 && signedIn) unauthorizedHook?.();
    throw new ApiError(`${where} failed: ${detail}`, detail, res.status);
  }
  return res;
}

/** Sign in. A 401 here means wrong credentials, not an ended session, so the hook is not called. */
export async function login(email: string, password: string): Promise<string> {
  const res = await request('/auth/login', { method: 'POST', body: { email, password }, signedIn: false });
  return (await res.json()).access_token;
}

// Unfinished tasks first; the server's order is kept within each group.
const byDone = (a: Task, b: Task): number => Number(a.status === 'done') - Number(b.status === 'done');
export const sortTasks = (tasks: Task[]): Task[] => [...tasks].sort(byDone);

export async function listPersonalTasks(): Promise<Task[]> {
  const res = await request('/tasks?personal=true&assigned_to_me=false');
  return sortTasks((await res.json()) as Task[]);
}

export const createPersonalTask = async (title: string): Promise<Task> =>
  (await request('/tasks', { method: 'POST', body: { title } })).json();

export const setTaskStatus = async (id: number, status: TaskStatus): Promise<Task> =>
  (await request(`/tasks/${id}`, { method: 'PATCH', body: { status } })).json();

export const deletePersonalTask = async (id: number): Promise<void> => {
  await request(`/tasks/${id}`, { method: 'DELETE' });
};
