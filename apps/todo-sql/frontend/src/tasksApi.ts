import { request } from './http';

export type TaskStatus = 'backlog' | 'in_progress' | 'done';

export const STATUSES: TaskStatus[] = ['backlog', 'in_progress', 'done'];

export const STATUS_NAMES: Record<TaskStatus, string> = {
  backlog: 'Backlog',
  in_progress: 'In progress',
  done: 'Done',
};

export const PRIORITY_NAMES: Record<number, string> = { 1: 'High', 2: 'Normal', 3: 'Low' };

export interface TaskInput {
  title: string;
  description: string;
  status: TaskStatus;
  priority: number;
  assignee_id: number | null;
  due_date: string | null;
  milestone_id: number | null;
  tags: string[];
}

export interface Task extends TaskInput {
  id: number;
  project_id: number | null; // null: a personal task, seen only by its creator
  assignee_email: string | null;
  creator_id: number | null;
  created_at: string;
  completed_at: string | null;
  depends_on: number[]; // ids of the tasks this one waits for
  blocked: boolean; // some of them is not done
}

const tasksOf = (projectId: number) => `/projects/${projectId}/tasks`;

export function getTasks(projectId: number): Promise<Task[]> {
  return request<Task[]>(tasksOf(projectId));
}

export function createTask(projectId: number, task: Partial<TaskInput> & { title: string }): Promise<Task> {
  return request<Task>(tasksOf(projectId), {
    method: 'POST',
    body: JSON.stringify(task),
  });
}

// only the fields sent are changed
export function updateTask(projectId: number, id: number, change: Partial<TaskInput>): Promise<Task> {
  return request<Task>(`${tasksOf(projectId)}/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(change),
  });
}

// `id` waits for `dependsOnId`; the backend refuses cycles with 409
export function addDependency(projectId: number, id: number, dependsOnId: number): Promise<Task> {
  return request<Task>(`${tasksOf(projectId)}/${id}/dependencies`, {
    method: 'POST',
    body: JSON.stringify({ depends_on_id: dependsOnId }),
  });
}

export function removeDependency(projectId: number, id: number, dependsOnId: number): Promise<Task> {
  return request<Task>(`${tasksOf(projectId)}/${id}/dependencies/${dependsOnId}`, { method: 'DELETE' });
}

export function deleteTask(projectId: number, id: number): Promise<void> {
  return request<void>(`${tasksOf(projectId)}/${id}`, { method: 'DELETE' });
}

// a task seen across projects
export interface MyTask extends Task {
  project_name: string | null; // null: a personal task
  role: string; // the signed-in user's role in the task's project ('owner' for a personal task)
}

export interface MyTaskParams {
  assignedToMe?: boolean; // default true
  status?: TaskStatus | '';
  q?: string;
  tag?: string;
  projectId?: number | null;
  personal?: boolean; // only the personal tasks; wins over projectId
}

// the personal tasks and those of every project the user belongs to: unfinished first, then by due date
export function listMyTasks(params: MyTaskParams = {}): Promise<MyTask[]> {
  const query = new URLSearchParams();
  if (params.assignedToMe === false) query.set('assigned_to_me', 'false');
  if (params.status) query.set('status', params.status);
  if (params.q?.trim()) query.set('q', params.q.trim());
  if (params.tag) query.set('tag', params.tag);
  if (params.personal) query.set('personal', 'true');
  else if (params.projectId != null) query.set('project_id', String(params.projectId));
  const text = query.toString();
  return request<MyTask[]>(text ? `/tasks?${text}` : '/tasks');
}

// what a personal task can hold: no assignee, milestone or tags, those belong to a project
export interface PersonalTaskInput {
  title: string;
  description: string;
  status: TaskStatus;
  priority: number;
  due_date: string | null;
}

export function createPersonalTask(task: Partial<PersonalTaskInput> & { title: string }): Promise<Task> {
  return request<Task>('/tasks', { method: 'POST', body: JSON.stringify(task) });
}

// only the fields sent change; project_id moves the task into that project
export function updatePersonalTask(id: number, change: Partial<PersonalTaskInput> & { project_id?: number }): Promise<Task> {
  return request<Task>(`/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(change) });
}

export function deletePersonalTask(id: number): Promise<void> {
  return request<void>(`/tasks/${id}`, { method: 'DELETE' });
}
