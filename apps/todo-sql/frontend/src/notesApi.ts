import { request } from './http'

export type NoteKind = 'note' | 'article' | 'video' | 'book' | 'link'

export const KINDS: NoteKind[] = ['note', 'article', 'video', 'book', 'link']

export const KIND_NAMES: Record<NoteKind, string> = {
  note: 'Note',
  article: 'Article',
  video: 'Video',
  book: 'Book',
  link: 'Link',
}

export interface NoteInput {
  title: string
  kind: NoteKind
  body: string
  url: string | null
  author: string
  tags: string[]
  projectId: number | null
}

export interface Note {
  id: number
  owner_id: number
  owner_email: string
  project_id: number | null
  project_name: string | null
  kind: NoteKind
  title: string
  body: string
  url: string | null
  author: string
  tags: string[]
  created_at: string
  updated_at: string
  can_edit: boolean
}

export interface NotePage {
  total: number
  items: Note[]
}

export interface NoteParams {
  q?: string
  kind?: NoteKind | ''
  tag?: string
  projectId?: number | null
  personal?: boolean
  limit?: number
  offset?: number
}

export function listNotes(params: NoteParams = {}): Promise<NotePage> {
  const query = new URLSearchParams()
  const q = params.q?.trim()
  if (q) query.set('q', q)
  if (params.kind) query.set('kind', params.kind)
  if (params.tag) query.set('tag', params.tag)
  if (params.personal) {
    query.set('personal', 'true')
  } else if (params.projectId !== null && params.projectId !== undefined) {
    query.set('project_id', String(params.projectId))
  }
  if (params.limit !== undefined) query.set('limit', String(params.limit))
  if (params.offset) query.set('offset', String(params.offset))
  const text = query.toString()
  return request<NotePage>(text ? `/notes?${text}` : '/notes')
}

export function listNoteTags(): Promise<string[]> {
  return request<string[]>('/notes/tags')
}

export function createNote(input: NoteInput): Promise<Note> {
  const { projectId, ...fields } = input
  return request<Note>('/notes', {
    method: 'POST',
    body: JSON.stringify({ ...fields, project_id: projectId }),
  })
}

export function updateNote(id: number, input: NoteInput): Promise<Note> {
  const { projectId: _projectId, ...fields } = input
  return request<Note>(`/notes/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(fields),
  })
}

export function deleteNote(id: number): Promise<void> {
  return request<void>(`/notes/${id}`, { method: 'DELETE' })
}