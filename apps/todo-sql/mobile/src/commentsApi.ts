// src/commentsApi.ts
import { request } from './http';

export type CommentTarget =
  | { type: 'task'; projectId: number; taskId: number }
  | { type: 'note'; noteId: number };

export type Comment = {
  id: number;
  author_id: number;
  author_email: string;
  body: string;
  created_at: string;
  can_delete: boolean;
};

export type CommentList = {
  can_write: boolean;
  items: Comment[];
};

function basePath(target: CommentTarget): string {
  if (target.type === 'task') {
    return `/projects/${target.projectId}/tasks/${target.taskId}/comments`;
  }
  return `/notes/${target.noteId}/comments`;
}

export async function listComments(target: CommentTarget): Promise<CommentList> {
  const response = await request(basePath(target));
  return (await response.json()) as CommentList;
}

export async function addComment(target: CommentTarget, body: string): Promise<Comment> {
  const response = await request(basePath(target), {
    method: 'POST',
    body: { body },
  });
  return (await response.json()) as Comment;
}

export async function deleteComment(target: CommentTarget, id: number): Promise<void> {
  await request(`${basePath(target)}/${id}`, { method: 'DELETE' });
}