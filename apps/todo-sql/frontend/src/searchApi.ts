import { request } from './http'
import type { Task, TaskStatus } from './tasksApi'

export interface TaskHit extends Task {
  project_name: string
}

export interface SearchResult {
  total: number
  items: TaskHit[]
}

export interface SearchParams {
  q?: string
  projectId?: number | null
  tag?: string
  status?: TaskStatus | ''
  assigneeId?: number | null
  limit?: number
  offset?: number
}

export function searchTasks(params: SearchParams): Promise<SearchResult> {
  const query = new URLSearchParams()
  const q = params.q?.trim()
  if (q) query.set('q', q)
  if (params.projectId !== null && params.projectId !== undefined) {
    query.set('project_id', String(params.projectId))
  }
  if (params.tag) query.set('tag', params.tag)
  if (params.status) query.set('status', params.status)
  if (params.assigneeId !== null && params.assigneeId !== undefined) {
    query.set('assignee_id', String(params.assigneeId))
  }
  if (params.limit) query.set('limit', String(params.limit))
  if (params.offset) query.set('offset', String(params.offset))
  const text = query.toString()
  return request<SearchResult>(text ? `/search?${text}` : '/search')
}

export function listTags(projectId: number): Promise<string[]> {
  return request<string[]>(`/projects/${projectId}/tags`)
}