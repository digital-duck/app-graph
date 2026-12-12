// src/projectsApi.ts
import { request } from './http'
import { today } from './labels'

export type ProjectStatus = 'planned' | 'active' | 'on_hold' | 'done' | 'archived'
export type Role = 'owner' | 'manager' | 'member' | 'viewer'

export const PROJECT_STATUSES: ProjectStatus[] = ['planned', 'active', 'on_hold', 'done', 'archived']

export const PROJECT_STATUS_NAMES: Record<ProjectStatus, string> = {
  planned: 'Planned',
  active: 'Active',
  on_hold: 'On hold',
  done: 'Done',
  archived: 'Archived',
}

export const ROLES: Role[] = ['owner', 'manager', 'member', 'viewer']

export const ROLE_NAMES: Record<Role, string> = {
  owner: 'Owner',
  manager: 'Manager',
  member: 'Member',
  viewer: 'Viewer',
}

export type ProjectInput = {
  name: string
  description: string
  status: ProjectStatus
  start_date: string | null
  due_date: string | null
}

export type Project = ProjectInput & {
  id: number
  role: Role
  task_count: number
  open_task_count: number
}

export type ProjectProgress = {
  project_id: number
  name: string
  status: string
  total: number
  done: number
  overdue: number
  percent_done: number
}

export async function listProjects(): Promise<Project[]> {
  const response = await request('/projects')
  return (await response.json()) as Project[]
}

export async function getProject(id: number): Promise<Project> {
  const response = await request(`/projects/${id}`)
  return (await response.json()) as Project
}

export async function createProject(input: ProjectInput): Promise<Project> {
  const response = await request('/projects', { method: 'POST', body: input })
  return (await response.json()) as Project
}

export async function updateProject(id: number, input: ProjectInput): Promise<Project> {
  const response = await request(`/projects/${id}`, { method: 'PUT', body: input })
  return (await response.json()) as Project
}

export async function deleteProject(id: number): Promise<void> {
  await request(`/projects/${id}`, { method: 'DELETE' })
}

export async function listProjectProgress(): Promise<ProjectProgress[]> {
  const response = await request(`/reports/projects?today=${encodeURIComponent(today())}`)
  return (await response.json()) as ProjectProgress[]
}