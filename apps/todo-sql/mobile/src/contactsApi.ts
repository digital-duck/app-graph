import { request } from './http';

export type ContactKind = 'person' | 'organisation';
export const CONTACT_KINDS: ContactKind[] = ['person', 'organisation'];

export type DetailKind = 'email' | 'phone' | 'address' | 'url';
export const DETAIL_KINDS: DetailKind[] = ['email', 'phone', 'address', 'url'];

export type Detail = { kind: DetailKind; label: string; value: string };

export type ContactInput = {
  name: string;
  kind: ContactKind;
  organisation: string;
  job_title: string;
  notes: string;
  details: Detail[];
  tags: string[];
  project_id: number | null;
};

export type ContactChanges = Partial<Omit<ContactInput, 'project_id'>>;

export type Contact = Omit<ContactInput, 'project_id'> & {
  id: number;
  owner_id: number;
  project_id: number | null;
  project_name: string | null;
  tasks: { id: number; project_id: number; title: string }[];
  linked_notes: { id: number; title: string }[];
  created_at: string;
  updated_at: string;
  can_edit: boolean;
};

export type ContactPage = { total: number; items: Contact[] };

export type ContactQuery = {
  q?: string;
  kind?: ContactKind;
  tag?: string;
  project_id?: number;
  personal?: boolean;
  limit?: number;
  offset?: number;
};

function buildQueryString(query: ContactQuery): string {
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

export async function listContacts(query: ContactQuery = {}): Promise<ContactPage> {
  const response = await request(`/contacts${buildQueryString(query)}`);
  return (await response.json()) as ContactPage;
}

export async function listContactTags(): Promise<string[]> {
  const response = await request('/contacts/tags');
  return (await response.json()) as string[];
}

export async function getContact(id: number): Promise<Contact> {
  const response = await request(`/contacts/${id}`);
  return (await response.json()) as Contact;
}

export async function createContact(input: ContactInput): Promise<Contact> {
  const response = await request('/contacts', { method: 'POST', body: input });
  return (await response.json()) as Contact;
}

export async function updateContact(
  id: number,
  changes: ContactChanges,
): Promise<Contact> {
  const response = await request(`/contacts/${id}`, {
    method: 'PATCH',
    body: changes,
  });
  return (await response.json()) as Contact;
}

export async function deleteContact(id: number): Promise<void> {
  await request(`/contacts/${id}`, { method: 'DELETE' });
}