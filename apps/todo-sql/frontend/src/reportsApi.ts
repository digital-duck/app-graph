import { today } from './dates';
import { request } from './http';
import type { TaskStatus } from './tasksApi';

export interface OverdueTask {
  id: number;
  title: string;
  due_date: string;
  priority: number;
  assignee_email: string | null;
}

export interface Workload {
  assignee_id: number | null; // null: tasks nobody has been given
  email: string | null;
  open: number;
  done: number;
}

export interface MilestoneProgress {
  id: number;
  name: string;
  due_date: string | null;
  task_count: number;
  done_count: number;
  overdue: boolean;
}

export interface BurndownPoint {
  date: string;
  remaining: number;
}

export interface ProjectReport {
  total: number;
  percent_done: number;
  by_status: Record<TaskStatus, number>;
  blocked: number;
  overdue: OverdueTask[];
  workload: Workload[];
  milestones: MilestoneProgress[];
  burndown: BurndownPoint[];
  untracked: number; // finished tasks with no recorded finish day: not in the burndown
}

export interface ProjectProgress {
  project_id: number;
  name: string;
  status: string;
  total: number;
  done: number;
  overdue: number;
  percent_done: number;
}

// "today" is the viewer's own date, so that overdue agrees with what the task list shows
export function getProjectReport(projectId: number): Promise<ProjectReport> {
  return request<ProjectReport>(`/projects/${projectId}/report?today=${today()}`);
}

export function getProjectsProgress(): Promise<ProjectProgress[]> {
  return request<ProjectProgress[]>(`/reports/projects?today=${today()}`);
}
