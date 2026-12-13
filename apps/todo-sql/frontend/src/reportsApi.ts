import { today } from './dates'
import { request } from './http'
import type { TaskStatus } from './tasksApi'

export interface OverdueTask {
  id: number
  title: string
  due_date: string
  priority: number
  assignee_email: string | null
}

export interface Workload {
  assignee_id: number | null
  email: string | null
  open: number
  done: number
}

export interface MilestoneProgress {
  id: number
  name: string
  due_date: string | null
  task_count: number
  done_count: number
  overdue: boolean
}

export interface BurndownPoint {
  date: string
  remaining: number
}

export interface ProjectReport {
  total: number
  percent_done: number
  by_status: Record<TaskStatus, number>
  blocked: number
  overdue: OverdueTask[]
  workload: Workload[]
  milestones: MilestoneProgress[]
  burndown: BurndownPoint[]
  untracked: number
}

export interface ProjectProgress {
  project_id: number
  name: string
  status: string
  total: number
  done: number
  overdue: number
  percent_done: number
}

export function getProjectReport(projectId: number): Promise<ProjectReport> {
  return request<ProjectReport>(`/projects/${projectId}/report?today=${today()}`)
}

export function getProjectsProgress(): Promise<ProjectProgress[]> {
  return request<ProjectProgress[]>(`/reports/projects?today=${today()}`)
}