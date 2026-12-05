import { request } from './http';

export interface User {
  id: number;
  email: string;
  is_admin: boolean;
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
