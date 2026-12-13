import { request } from './http'

export interface User {
  id: number
  email: string
  is_admin: boolean
  deleted: boolean
}

export interface Token {
  access_token: string
  token_type: string
}

export interface RegistrationStatus {
  open: boolean
}

export interface UserChange {
  email?: string
  password?: string
  is_admin?: boolean
}

export function registrationStatus(): Promise<RegistrationStatus> {
  return request<RegistrationStatus>('/auth/status')
}

export function listUsers(): Promise<User[]> {
  return request<User[]>('/auth/users')
}

export function register(email: string, password: string): Promise<User> {
  return request<User>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function login(email: string, password: string): Promise<Token> {
  return request<Token>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function fetchCurrentUser(): Promise<User> {
  return request<User>('/auth/me')
}

export function updateUser(id: number, change: UserChange): Promise<User> {
  return request<User>(`/auth/users/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(change),
  })
}

export function deleteUser(id: number): Promise<User> {
  return request<User>(`/auth/users/${id}`, { method: 'DELETE' })
}

export function restoreUser(id: number): Promise<User> {
  return request<User>(`/auth/users/${id}/restore`, { method: 'POST' })
}