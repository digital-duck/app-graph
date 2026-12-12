// src/projectTasksApi.ts
import { request } from './http'
import { STATUSES } from './labels'
import type { TaskStatus } from './tasksApi'

export type ProjectTaskInput = {
  title: string
  description: string
  status: TaskStatus
  priority: number
  due_date: string | null
  assignee_id: number | null
  milestone_id: number | null
  tags: string[]
}

export type ProjectTask = ProjectTaskInput & {
  id: number
  project_id: number | null
  assignee_email: string | null
  blocked: boolean
}

export type ProjectTaskChanges = Partial<ProjectTaskInput>

function statusRank(task: ProjectTask): number {
  return STATUSES.indexOf(task.status)
}

export async function listProjectTasks(
  projectId: number,
  options?: { mine?: boolean },
): Promise<ProjectTask[]> {
  const path = options?.mine
    ? `/tasks?assigned_to_me=true&project_id=${projectId}`
    : `/projects/${projectId}/tasks`
  const response = await request(path)
  const tasks = (await response.json()) as ProjectTask[]
  const unfinished = tasks
    .filter((task) => task.status !== 'done')
    .sort((a, b) => statusRank(a) - statusRank(b))
  const finished = tasks.filter((task) => task.status === 'done')
  return [...unfinished, ...finished]
}

export async function getProjectTask(
  projectId: number,
  id: number,
): Promise<ProjectTask | null> {
  const tasks = await listProjectTasks(projectId)
  return tasks.find((task) => task.id === id) ?? null
}

export async function createProjectTask(
  projectId: number,
  input: ProjectTaskInput,
): Promise<ProjectTask> {
  const response = await request(`/projects/${projectId}/tasks`, {
    method: 'POST',
    body: input,
  })
  return (await response.json()) as ProjectTask
}

export async function updateProjectTask(
  projectId: number,
  id: number,
  changes: ProjectTaskChanges,
): Promise<ProjectTask> {
  const response = await request(`/projects/${projectId}/tasks/${id}`, {
    method: 'PATCH',
    body: changes,
  })
  return (await response.json()) as ProjectTask
}

export async function deleteProjectTask(projectId: number, id: number): Promise<void> {
  await request(`/projects/${projectId}/tasks/${id}`, { method: 'DELETE' })
}