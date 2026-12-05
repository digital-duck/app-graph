import { request } from './http';

export interface Activity {
  id: number;
  actor_email: string | null;
  subject: string;
  action: 'added' | 'changed' | 'removed';
  summary: string;
  created_at: string;
}

export interface ActivityPage {
  items: Activity[]; // newest first
  more: boolean;
}

// before: only entries older than that id
export function listActivity(projectId: number, before?: number): Promise<ActivityPage> {
  const path = `/projects/${projectId}/activity`;
  return request<ActivityPage>(before === undefined ? path : `${path}?before=${before}`);
}
