// src/authApi.ts
import { request } from './http';

export type AuthUser = { id: number; email: string };

export async function login(email: string, password: string): Promise<string> {
  const response = await request('/auth/login', {
    method: 'POST',
    body: { email, password },
    signedIn: false,
  });
  const data = (await response.json()) as { access_token: string };
  return data.access_token;
}

export async function getMe(): Promise<AuthUser> {
  const response = await request('/auth/me');
  return (await response.json()) as AuthUser;
}