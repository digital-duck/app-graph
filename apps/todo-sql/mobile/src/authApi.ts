// src/authApi.ts
import { request } from './http';

type LoginResponse = {
  access_token: string;
};

export async function login(email: string, password: string): Promise<string> {
  const response = await request('/auth/login', {
    method: 'POST',
    body: { email, password },
    signedIn: false,
  });
  const data = (await response.json()) as LoginResponse;
  return data.access_token;
}