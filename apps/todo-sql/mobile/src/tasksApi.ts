import { request } from './http';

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

export type TaskQuery = { q?: string; status?: TaskStatus };

export type TaskChanges = Partial<
  Pick<Task, 'title' | 'description' | 'status' | 'priority' | 'due_date'>
>;

export function sortTasks(tasks: Task[]): Task[] {
  const unfinished = tasks.filter((task) => task.status !== 'done');
  const finished = tasks.filter((task) => task.status === 'done');
  return [...unfinished, ...finished];
}

export async function listPersonalTasks(query: TaskQuery = {}): Promise<Task[]> {
  const params = new URLSearchParams();
  params.set('personal', 'true');
  params.set('assigned_to_me', 'false');
  const text = query.q?.trim() ?? '';
  if (text.length > 0) {
    params.set('q', text);
  }
  if (query.status) {
    params.set('status', query.status);
  }
  const response = await request(`/tasks?${params.toString()}`);
  const tasks = (await response.json()) as Task[];
  return sortTasks(tasks);
}

export async function getPersonalTask(id: number): Promise<Task | null> {
  const tasks = await listPersonalTasks();
  return tasks.find((task) => task.id === id) ?? null;
}

export async function createPersonalTask(title: string): Promise<Task> {
  const response = await request('/tasks', { method: 'POST', body: { title } });
  return (await response.json()) as Task;
}

export async function updateTask(id: number, changes: TaskChanges): Promise<Task> {
  const response = await request(`/tasks/${id}`, { method: 'PATCH', body: changes });
  return (await response.json()) as Task;
}

export async function setTaskStatus(id: number, status: TaskStatus): Promise<Task> {
  return updateTask(id, { status });
}

export async function moveTaskToProject(id: number, projectId: number): Promise<Task> {
  const response = await request(`/tasks/${id}`, {
    method: 'PATCH',
    body: { project_id: projectId },
  });
  return (await response.json()) as Task;
}

export async function deletePersonalTask(id: number): Promise<void> {
  await request(`/tasks/${id}`, { method: 'DELETE' });
}