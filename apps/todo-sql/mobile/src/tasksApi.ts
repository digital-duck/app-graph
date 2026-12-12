// src/tasksApi.ts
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

export function sortTasks(tasks: Task[]): Task[] {
  const unfinished = tasks.filter((task) => task.status !== 'done');
  const finished = tasks.filter((task) => task.status === 'done');
  return [...unfinished, ...finished];
}

export async function listPersonalTasks(): Promise<Task[]> {
  const response = await request('/tasks?personal=true&assigned_to_me=false');
  const tasks = (await response.json()) as Task[];
  return sortTasks(tasks);
}

export async function createPersonalTask(title: string): Promise<Task> {
  const response = await request('/tasks', {
    method: 'POST',
    body: { title },
  });
  return (await response.json()) as Task;
}

export async function setTaskStatus(
  id: number,
  status: TaskStatus,
): Promise<Task> {
  const response = await request(`/tasks/${id}`, {
    method: 'PATCH',
    body: { status },
  });
  return (await response.json()) as Task;
}

export async function deletePersonalTask(id: number): Promise<void> {
  await request(`/tasks/${id}`, { method: 'DELETE' });
}