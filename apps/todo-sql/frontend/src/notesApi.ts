import { request } from './http';

export type NoteKind = 'note' | 'article' | 'video' | 'book' | 'link' | 'task';

export const KINDS: NoteKind[] = ['note', 'article', 'video', 'book', 'link', 'task'];

export const KIND_NAMES: Record<NoteKind, string> = {
  note: 'Note',
  article: 'Article',
  video: 'Video',
  book: 'Book',
  link: 'Link',
  task: 'Task',
};

// what the form edits; projectId null is a personal note (it can only be chosen when a note is created)
export interface NoteInput {
  title: string;
  kind: NoteKind;
  body: string;
  url: string | null;
  author: string;
  tags: string[];
  projectId: number | null;
  done?: boolean; // for a task; left out, it is not changed
}

export interface Note {
  id: number;
  owner_id: number;
  owner_email: string;
  project_id: number | null;
  project_name: string | null;
  kind: NoteKind;
  done: boolean;
  title: string;
  body: string;
  url: string | null;
  author: string;
  tags: string[];
  created_at: string;
  updated_at: string;
  can_edit: boolean;
}

export interface NotePage {
  total: number;
  items: Note[];
}

// every filter is optional; personal wins over projectId
export interface NoteParams {
  q?: string;
  kind?: NoteKind | '';
  tag?: string;
  projectId?: number | null;
  personal?: boolean;
  done?: boolean;
  limit?: number;
  offset?: number;
}

export function listNotes(params: NoteParams = {}): Promise<NotePage> {
  const query = new URLSearchParams();
  if (params.q?.trim()) query.set('q', params.q.trim());
  if (params.kind) query.set('kind', params.kind);
  if (params.tag) query.set('tag', params.tag);
  if (params.personal) query.set('personal', 'true');
  else if (params.projectId != null) query.set('project_id', String(params.projectId));
  if (params.done !== undefined) query.set('done', String(params.done));
  if (params.limit !== undefined) query.set('limit', String(params.limit));
  if (params.offset) query.set('offset', String(params.offset));
  const text = query.toString();
  return request<NotePage>(text ? `/notes?${text}` : '/notes');
}

export function listNoteTags(): Promise<string[]> {
  return request<string[]>('/notes/tags');
}

export function createNote(input: NoteInput): Promise<Note> {
  const { projectId, ...rest } = input;
  return request<Note>('/notes', { method: 'POST', body: JSON.stringify({ ...rest, project_id: projectId }) });
}

// a note never changes project, so projectId is not sent
export function updateNote(id: number, input: NoteInput): Promise<Note> {
  const { projectId: _projectId, ...rest } = input;
  return request<Note>(`/notes/${id}`, { method: 'PATCH', body: JSON.stringify(rest) });
}

export function deleteNote(id: number): Promise<void> {
  return request<void>(`/notes/${id}`, { method: 'DELETE' });
}

// tick a task off, or put it back
export function setNoteDone(id: number, done: boolean): Promise<Note> {
  return request<Note>(`/notes/${id}`, { method: 'PATCH', body: JSON.stringify({ done }) });
}
