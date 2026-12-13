import { request } from './http'

export type TaskStatus = 'backlog' | 'in_progress' | 'done'

export const STATUSES: TaskStatus[] = ['backlog', 'in_progress', 'done']

export const STATUS_NAMES: Record<TaskStatus, string> = {
  backlog: 'Backlog',
  in_progress: 'In progress',
  done: 'Done',
}

export const PRIORITY_NAMES: Record<number, string> = {
  1: 'High',
  2: 'Normal',
  3: 'Low',
}

export interface TaskInput {
  title: string
  description: string
  status: TaskStatus
  priority: number
  assignee_id: number | null
  due_date: string | null
  milestone_id: number | null
  tags: string[]
}

export interface Task extends TaskInput {
  id: number
  project_id: number | null
  assignee_email: string | null
  creator_id: number | null
  created_at: string
  completed_at: string | null
  depends_on: number[]
  blocked: boolean
}

export interface MyTask extends Task {
  project_name: string | null
  role: string
}

export interface MyTaskParams {
  assignedToMe?: boolean
  status?: TaskStatus | ''
  projectId?: number | null
  personal?: boolean
  q?: string
  tag?: string
}

export interface PersonalTaskInput {
  title: string
  description: string
  status: TaskStatus
  priority: number
  due_date: string | null
}

export function getTasks(projectId: number): Promise<Task[]> {
  return request<Task[]>(`/projects/${projectId}/tasks`)
}

export function createTask(
  projectId: number,
  task: Partial<TaskInput> & { title: string },
): Promise<Task> {
  return request<Task>(`/projects/${projectId}/tasks`, {
    method: 'POST',
    body: JSON.stringify(task),
  })
}

export function updateTask(
  projectId: number,
  id: number,
  change: Partial<TaskInput>,
): Promise<Task> {
  return request<Task>(`/projects/${projectId}/tasks/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(change),
  })
}

export function addDependency(
  projectId: number,
  id: number,
  dependsOnId: number,
): Promise<Task> {
  return request<Task>(`/projects/${projectId}/tasks/${id}/dependencies`, {
    method: 'POST',
    body: JSON.stringify({ depends_on_id: dependsOnId }),
  })
}

export function removeDependency(
  projectId: number,
  id: number,
  dependsOnId: number,
): Promise<Task> {
  return request<Task>(
    `/projects/${projectId}/tasks/${id}/dependencies/${dependsOnId}`,
    { method: 'DELETE' },
  )
}

export function deleteTask(projectId: number, id: number): Promise<void> {
  return request<void>(`/projects/${projectId}/tasks/${id}`, { method: 'DELETE' })
}

export function listMyTasks(params: MyTaskParams = {}): Promise<MyTask[]> {
  const query = new URLSearchParams()
  if (params.assignedToMe === false) query.set('assigned_to_me', 'false')
  if (params.status) query.set('status', params.status)
  const q = params.q?.trim()
  if (q) query.set('q', q)
  if (params.tag) query.set('tag', params.tag)
  if (params.personal) {
    query.set('personal', 'true')
  } else if (params.projectId !== null && params.projectId !== undefined) {
    query.set('project_id', String(params.projectId))
  }
  const text = query.toString()
  return request<MyTask[]>(text ? `/tasks?${text}` : '/tasks')
}

export function createPersonalTask(
  task: Partial<PersonalTaskInput> & { title: string },
): Promise<Task> {
  return request<Task>('/tasks', {
    method: 'POST',
    body: JSON.stringify(task),
  })
}

export function updatePersonalTask(
  id: number,
  change: Partial<PersonalTaskInput> & { project_id?: number },
): Promise<Task> {
  return request<Task>(`/tasks/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(change),
  })
}

export function deletePersonalTask(id: number): Promise<void> {
  return request<void>(`/tasks/${id}`, { method: 'DELETE' })
}