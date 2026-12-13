import type { ContactKind } from './contactsApi'
import { request } from './http'

export interface ContactRef {
  id: number
  name: string
  kind: ContactKind
  organisation: string
  email: string | null
  phone: string | null
}

export interface LinkList {
  can_link: boolean
  items: ContactRef[]
  candidates: ContactRef[]
}

export function taskContacts(projectId: number, taskId: number): string {
  return `/projects/${projectId}/tasks/${taskId}/contacts`
}

export function noteContacts(noteId: number): string {
  return `/notes/${noteId}/contacts`
}

export function listLinks(path: string): Promise<LinkList> {
  return request<LinkList>(path)
}

export function addLink(path: string, contactId: number): Promise<LinkList> {
  return request<LinkList>(path, {
    method: 'POST',
    body: JSON.stringify({ contact_id: contactId }),
  })
}

export function removeLink(path: string, contactId: number): Promise<void> {
  return request<void>(`${path}/${contactId}`, { method: 'DELETE' })
}