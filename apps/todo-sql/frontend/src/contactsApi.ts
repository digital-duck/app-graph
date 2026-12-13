import { request } from './http'

export type ContactKind = 'person' | 'organisation'
export type DetailKind = 'email' | 'phone' | 'address' | 'url'

export const CONTACT_KINDS: ContactKind[] = ['person', 'organisation']
export const CONTACT_KIND_NAMES: Record<ContactKind, string> = { person: 'Person', organisation: 'Organization' }
export const DETAIL_KINDS: DetailKind[] = ['email', 'phone', 'address', 'url']
export const DETAIL_NAMES: Record<DetailKind, string> = {
  email: 'Email',
  phone: 'Phone',
  address: 'Address',
  url: 'Web address',
}

export interface Detail {
  kind: DetailKind
  label: string
  value: string
}

export interface ContactInput {
  name: string
  kind: ContactKind
  organisation: string
  job_title: string
  notes: string
  details: Detail[]
  tags: string[]
  projectId: number | null
}

export interface Contact {
  id: number
  owner_id: number
  project_id: number | null
  project_name: string | null
  kind: ContactKind
  name: string
  organisation: string
  job_title: string
  notes: string
  details: Detail[]
  tags: string[]
  tasks: { id: number; project_id: number; title: string }[]
  linked_notes: { id: number; title: string }[]
  created_at: string
  updated_at: string
  can_edit: boolean
}

export interface ContactPage {
  total: number
  items: Contact[]
}

export interface ContactParams {
  q?: string
  kind?: ContactKind | ''
  tag?: string
  organisation?: string
  projectId?: number | null
  personal?: boolean
  limit?: number
  offset?: number
}

export function listContacts(params: ContactParams = {}): Promise<ContactPage> {
  const query = new URLSearchParams()
  const q = params.q?.trim()
  const organisation = params.organisation?.trim()
  if (q) query.set('q', q)
  if (params.kind) query.set('kind', params.kind)
  if (params.tag) query.set('tag', params.tag)
  if (organisation) query.set('organisation', organisation)
  if (params.personal) query.set('personal', 'true')
  else if (params.projectId !== undefined && params.projectId !== null) {
    query.set('project_id', String(params.projectId))
  }
  if (params.limit !== undefined) query.set('limit', String(params.limit))
  if (params.offset) query.set('offset', String(params.offset))
  const qs = query.toString()
  return request<ContactPage>(qs ? `/contacts?${qs}` : '/contacts')
}

export function listContactTags(): Promise<string[]> {
  return request<string[]>('/contacts/tags')
}

export function createContact(input: ContactInput): Promise<Contact> {
  const { projectId, ...rest } = input
  return request<Contact>('/contacts', {
    method: 'POST',
    body: JSON.stringify({ ...rest, project_id: projectId }),
  })
}

export function updateContact(id: number, input: ContactInput): Promise<Contact> {
  const { projectId: _projectId, ...rest } = input
  return request<Contact>(`/contacts/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(rest),
  })
}

export function deleteContact(id: number): Promise<void> {
  return request<void>(`/contacts/${id}`, { method: 'DELETE' })
}

export function detailLink(detail: Detail): string | null {
  switch (detail.kind) {
    case 'url':
      return /^https?:\/\//i.test(detail.value) ? detail.value : null
    case 'email':
      return `mailto:${encodeURIComponent(detail.value).replace('%40', '@')}`
    case 'phone':
      return `tel:${detail.value.replace(/[^\d+*#]/g, '')}`
    case 'address':
      return null
  }
}