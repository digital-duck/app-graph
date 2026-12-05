import { request } from './http';

export interface MilestoneInput {
  name: string;
  due_date: string | null;
}

export interface Milestone extends MilestoneInput {
  id: number;
  project_id: number;
  task_count: number;
  done_count: number;
}

const milestonesOf = (projectId: number) => `/projects/${projectId}/milestones`;

export function listMilestones(projectId: number): Promise<Milestone[]> {
  return request<Milestone[]>(milestonesOf(projectId));
}

export function createMilestone(projectId: number, milestone: MilestoneInput): Promise<Milestone> {
  return request<Milestone>(milestonesOf(projectId), {
    method: 'POST',
    body: JSON.stringify(milestone),
  });
}

export function updateMilestone(projectId: number, id: number, milestone: MilestoneInput): Promise<Milestone> {
  return request<Milestone>(`${milestonesOf(projectId)}/${id}`, {
    method: 'PUT',
    body: JSON.stringify(milestone),
  });
}

export function deleteMilestone(projectId: number, id: number): Promise<void> {
  return request<void>(`${milestonesOf(projectId)}/${id}`, { method: 'DELETE' });
}
