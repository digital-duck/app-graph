import { request } from './http';

export type ProjectStatus = 'planned' | 'active' | 'on_hold' | 'done' | 'archived';
export type Role = 'owner' | 'manager' | 'member' | 'viewer';

export const STATUS_LABELS: Record<ProjectStatus, string> = {
  planned: 'Planned',
  active: 'Active',
  on_hold: 'On hold',
  done: 'Done',
  archived: 'Archived',
};

export const ROLES: Role[] = ['owner', 'manager', 'member', 'viewer'];

export interface ProjectInput {
  name: string;
  description: string;
  status: ProjectStatus;
  start_date: string | null;
  due_date: string | null;
}

export interface Project extends ProjectInput {
  id: number;
  role: Role;
  task_count: number;
  open_task_count: number;
}

export interface Member {
  user_id: number;
  email: string;
  role: Role;
}

export function listProjects(): Promise<Project[]> {
  return request<Project[]>('/projects');
}

export function getProject(projectId: number): Promise<Project> {
  return request<Project>(`/projects/${projectId}`);
}

export function createProject(project: ProjectInput): Promise<Project> {
  return request<Project>('/projects', { method: 'POST', body: JSON.stringify(project) });
}

export function updateProject(projectId: number, project: ProjectInput): Promise<Project> {
  return request<Project>(`/projects/${projectId}`, { method: 'PUT', body: JSON.stringify(project) });
}

export function deleteProject(projectId: number): Promise<void> {
  return request<void>(`/projects/${projectId}`, { method: 'DELETE' });
}

export function listMembers(projectId: number): Promise<Member[]> {
  return request<Member[]>(`/projects/${projectId}/members`);
}

export function addMember(projectId: number, email: string, role: Role): Promise<Member> {
  return request<Member>(`/projects/${projectId}/members`, { method: 'POST', body: JSON.stringify({ email, role }) });
}

export function setMemberRole(projectId: number, userId: number, role: Role): Promise<Member> {
  return request<Member>(`/projects/${projectId}/members/${userId}`, { method: 'PUT', body: JSON.stringify({ role }) });
}

export function removeMember(projectId: number, userId: number): Promise<void> {
  return request<void>(`/projects/${projectId}/members/${userId}`, { method: 'DELETE' });
}
