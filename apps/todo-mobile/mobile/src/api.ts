// Client for the todo backend in apps/todo/backend.
import Constants from 'expo-constants';

export type Todo = { id: number; title: string; completed: boolean };

// A phone's "localhost" is the phone itself. Expo knows the address it loaded
// the app from (this computer), so use that host with the backend's port.
// Set EXPO_PUBLIC_API_URL to point somewhere else.
const devHost = Constants.expoConfig?.hostUri?.split(':')[0] ?? 'localhost';
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? `http://${devHost}:8000`;

async function request(path: string, method = 'GET', body?: unknown): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const res = await fetch(`${API_URL}${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(`Server returned ${res.status}`);
    return res;
  } catch (e) {
    const reason = e instanceof Error ? e.message : String(e);
    throw new Error(`${method} ${API_URL}${path} failed: ${reason}`);
  } finally {
    clearTimeout(timer);
  }
}

export const listTodos = async (): Promise<Todo[]> => (await request('/todos')).json();

export const createTodo = async (title: string): Promise<Todo> =>
  (await request('/todos', 'POST', { title })).json();

export const setCompleted = async (id: number, completed: boolean): Promise<Todo> =>
  (await request(`/todos/${id}`, 'PUT', { completed })).json();

export const deleteTodo = async (id: number): Promise<void> => {
  await request(`/todos/${id}`, 'DELETE');
};
