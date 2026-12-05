import { request } from './http';

export interface Comment {
  id: number;
  author_id: number;
  author_email: string;
  body: string;
  created_at: string;
  can_delete: boolean;
}

export interface CommentList {
  can_write: boolean;
  items: Comment[]; // oldest first
}

// where a thread lives; every function takes one of these paths
export function taskComments(projectId: number, taskId: number): string {
  return `/projects/${projectId}/tasks/${taskId}/comments`;
}

export function noteComments(noteId: number): string {
  return `/notes/${noteId}/comments`;
}

export function listComments(path: string): Promise<CommentList> {
  return request<CommentList>(path);
}

export function addComment(path: string, body: string): Promise<Comment> {
  return request<Comment>(path, { method: 'POST', body: JSON.stringify({ body }) });
}

export function deleteComment(path: string, id: number): Promise<void> {
  return request<void>(`${path}/${id}`, { method: 'DELETE' });
}
