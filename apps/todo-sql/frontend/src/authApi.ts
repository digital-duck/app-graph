import { request } from './http';

export interface User {
  id: number;
  email: string;
  is_admin: boolean;
  deleted: boolean; // deleted by an admin: cannot sign in, keeps everything it owns
}

export interface Token {
  access_token: string;
  token_type: string;
}

export interface RegistrationStatus {
  open: boolean;
}

// open only while there is no account yet
export function registrationStatus(): Promise<RegistrationStatus> {
  return request<RegistrationStatus>('/auth/status');
}

export function listUsers(): Promise<User[]> {
  return request<User[]>('/auth/users');
}

// the first account needs no token; after that the signed-in user must be an admin
export function register(email: string, password: string): Promise<User> {
  return request<User>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export function login(email: string, password: string): Promise<Token> {
  return request<Token>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export function fetchCurrentUser(): Promise<User> {
  return request<User>('/auth/me');
}

export interface UserChange {
  email?: string;
  password?: string;
  is_admin?: boolean;
}

// admins only; only the fields sent change
export function updateUser(id: number, change: UserChange): Promise<User> {
  return request<User>(`/auth/users/${id}`, { method: 'PATCH', body: JSON.stringify(change) });
}

// admins only; a soft delete: the account can no longer sign in but keeps its projects, tasks, notes and contacts.
// The backend refuses the caller's own account and the last admin (409); the account comes back marked deleted
export function deleteUser(id: number): Promise<User> {
  return request<User>(`/auth/users/${id}`, { method: 'DELETE' });
}

export function restoreUser(id: number): Promise<User> {
  return request<User>(`/auth/users/${id}/restore`, { method: 'POST' });
}
