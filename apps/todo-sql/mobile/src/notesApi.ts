import { request } from './http';

export type NoteKind = 'note' | 'article' | 'video' | 'book' | 'link';

export const NOTE_KINDS: NoteKind[] = ['note', 'article', 'video', 'book', 'link'];

export type NoteInput = {
  title: string;
  kind: NoteKind;
  body: string;
  url: string | null;
  author: string;
  tags: string[];
  project_id: number | null;
};

export type NoteChanges = Partial<Omit<NoteInput, 'project_id'>>;

export type Note = Omit<NoteInput, 'project_id'> & {
  id: number;
  owner_id: number;
  owner_email: string;
  project_id: number | null;
  project_name: string | null;
  created_at: string;
  updated_at: string;
  can_edit: boolean;
};

export type NotePage = { total: number; items: Note[] };

export type NoteQuery = {
  q?: string;
  kind?: NoteKind;
  tag?: string;
  project_id?: number;
  personal?: boolean;
  limit?: number;
  offset?: number;
};

function buildQueryString(query: NoteQuery): string {
  const params: string[] = [];
  const add = (key: string, value: string | number) => {
    params.push(`${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`);
  };

  const q = query.q?.trim();
  if (q) add('q', q);
  if (query.kind !== undefined) add('kind', query.kind);
  if (query.tag !== undefined) add('tag', query.tag);
  if (query.project_id !== undefined) add('project_id', query.project_id);
  if (query.personal === true) add('personal', 'true');
  if (query.limit !== undefined) add('limit', query.limit);
  if (query.offset !== undefined) add('offset', query.offset);

  return params.length > 0 ? `?${params.join('&')}` : '';
}

export async function listNotes(query: NoteQuery = {}): Promise<NotePage> {
  const response = await request(`/notes${buildQueryString(query)}`);
  return (await response.json()) as NotePage;
}

export async function listNoteTags(): Promise<string[]> {
  const response = await request('/notes/tags');
  return (await response.json()) as string[];
}

export async function getNote(id: number): Promise<Note> {
  const response = await request(`/notes/${id}`);
  return (await response.json()) as Note;
}

export async function createNote(input: NoteInput): Promise<Note> {
  const response = await request('/notes', { method: 'POST', body: input });
  return (await response.json()) as Note;
}

export async function updateNote(id: number, changes: NoteChanges): Promise<Note> {
  const response = await request(`/notes/${id}`, { method: 'PATCH', body: changes });
  return (await response.json()) as Note;
}

export async function deleteNote(id: number): Promise<void> {
  await request(`/notes/${id}`, { method: 'DELETE' });
}