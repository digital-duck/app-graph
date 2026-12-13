import { request } from './http';

export type LinkTarget =
  | { type: 'task'; projectId: number; taskId: number }
  | { type: 'note'; noteId: number };

export type ContactRef = {
  id: number;
  name: string;
  kind: 'person' | 'organisation';
  organisation: string;
  email: string | null;
  phone: string | null;
};

export type LinkList = {
  can_link: boolean;
  items: ContactRef[];
  candidates: ContactRef[];
};

function basePath(target: LinkTarget): string {
  if (target.type === 'task') {
    return `/projects/${target.projectId}/tasks/${target.taskId}/contacts`;
  }
  return `/notes/${target.noteId}/contacts`;
}

export async function listLinks(target: LinkTarget): Promise<LinkList> {
  const response = await request(basePath(target));
  return (await response.json()) as LinkList;
}

export async function linkContact(
  target: LinkTarget,
  contactId: number,
): Promise<LinkList> {
  const response = await request(basePath(target), {
    method: 'POST',
    body: { contact_id: contactId },
  });
  return (await response.json()) as LinkList;
}

export async function unlinkContact(
  target: LinkTarget,
  contactId: number,
): Promise<void> {
  await request(`${basePath(target)}/${contactId}`, { method: 'DELETE' });
}