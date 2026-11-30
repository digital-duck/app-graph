import { BACKEND_FASTAPI_PORT } from './config'

export const BASE_URL = `http://localhost:${BACKEND_FASTAPI_PORT}`

export interface UserResponse {
  username: string
  email: string
  bio: string
  image: string | null
  token: string
}

export interface ProfileResponse {
  username: string
  bio: string
  image: string | null
  following: boolean
}

export interface ArticleResponse {
  slug: string
  title: string
  description: string
  body: string
  tagList: string[]
  createdAt: string
  updatedAt: string
  favorited: boolean
  favoritesCount: number
  author: ProfileResponse
}

export interface ArticleListResponse {
  articles: ArticleResponse[]
  articlesCount: number
}

export interface CommentResponse {
  id: number
  body: string
  createdAt: string
  updatedAt: string
  author: ProfileResponse
}

export interface CommentListResponse {
  comments: CommentResponse[]
}

export interface TagListResponse {
  tags: string[]
}

interface ArticleQueryParams {
  tag?: string
  author?: string
  favorited?: string
  limit?: number
  offset?: number
}

interface PaginationParams {
  limit?: number
  offset?: number
}

function buildHeaders(token?: string | null, hasBody = false): Record<string, string> {
  const headers: Record<string, string> = {}
  if (hasBody) headers['Content-Type'] = 'application/json'
  if (token) headers['Authorization'] = `Bearer ${token}`
  return headers
}

async function ensureOk(response: Response): Promise<void> {
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`)
  }
}

async function requestJson<T>(
  path: string,
  method: string,
  token?: string | null,
  data?: unknown,
): Promise<T> {
  const hasBody = data !== undefined
  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: buildHeaders(token, hasBody),
    body: hasBody ? JSON.stringify(data) : undefined,
  })
  await ensureOk(response)
  return (await response.json()) as T
}

async function requestVoid(path: string, method: string, token: string): Promise<void> {
  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: buildHeaders(token),
  })
  await ensureOk(response)
}

function buildQuery(params?: Record<string, string | number | undefined>): string {
  if (!params) return ''
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) search.set(key, String(value))
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

export async function registerUser(
  username: string,
  email: string,
  password: string,
): Promise<UserResponse> {
  return requestJson<UserResponse>('/users', 'POST', undefined, { username, email, password })
}

export async function loginUser(email: string, password: string): Promise<UserResponse> {
  return requestJson<UserResponse>('/users/login', 'POST', undefined, { email, password })
}

export async function getCurrentUser(token: string): Promise<UserResponse> {
  return requestJson<UserResponse>('/user', 'GET', token)
}

export async function updateUser(
  token: string,
  data: Partial<{ email: string; password: string; bio: string; image: string }>,
): Promise<UserResponse> {
  return requestJson<UserResponse>('/user', 'PUT', token, data)
}

export async function getProfile(username: string, token?: string): Promise<ProfileResponse> {
  return requestJson<ProfileResponse>(`/profiles/${encodeURIComponent(username)}`, 'GET', token)
}

export async function followUser(username: string, token: string): Promise<ProfileResponse> {
  return requestJson<ProfileResponse>(
    `/profiles/${encodeURIComponent(username)}/follow`,
    'POST',
    token,
  )
}

export async function unfollowUser(username: string, token: string): Promise<ProfileResponse> {
  return requestJson<ProfileResponse>(
    `/profiles/${encodeURIComponent(username)}/follow`,
    'DELETE',
    token,
  )
}

export async function getArticles(
  params?: ArticleQueryParams,
  token?: string,
): Promise<ArticleListResponse> {
  return requestJson<ArticleListResponse>(`/articles${buildQuery(params)}`, 'GET', token)
}

export async function getFeed(token: string, params?: PaginationParams): Promise<ArticleListResponse> {
  return requestJson<ArticleListResponse>(`/articles/feed${buildQuery(params)}`, 'GET', token)
}

export async function getArticle(slug: string, token?: string): Promise<ArticleResponse> {
  return requestJson<ArticleResponse>(`/articles/${encodeURIComponent(slug)}`, 'GET', token)
}

export async function createArticle(
  data: { title: string; description: string; body: string; tagList: string[] },
  token: string,
): Promise<ArticleResponse> {
  return requestJson<ArticleResponse>('/articles', 'POST', token, data)
}

export async function updateArticle(
  slug: string,
  data: Partial<{ title: string; description: string; body: string }>,
  token: string,
): Promise<ArticleResponse> {
  return requestJson<ArticleResponse>(`/articles/${encodeURIComponent(slug)}`, 'PUT', token, data)
}

export async function deleteArticle(slug: string, token: string): Promise<void> {
  return requestVoid(`/articles/${encodeURIComponent(slug)}`, 'DELETE', token)
}

export async function favoriteArticle(slug: string, token: string): Promise<ArticleResponse> {
  return requestJson<ArticleResponse>(
    `/articles/${encodeURIComponent(slug)}/favorite`,
    'POST',
    token,
  )
}

export async function unfavoriteArticle(slug: string, token: string): Promise<ArticleResponse> {
  return requestJson<ArticleResponse>(
    `/articles/${encodeURIComponent(slug)}/favorite`,
    'DELETE',
    token,
  )
}

export async function getComments(slug: string, token?: string): Promise<CommentListResponse> {
  return requestJson<CommentListResponse>(
    `/articles/${encodeURIComponent(slug)}/comments`,
    'GET',
    token,
  )
}

export async function addComment(
  slug: string,
  body: string,
  token: string,
): Promise<CommentResponse> {
  return requestJson<CommentResponse>(
    `/articles/${encodeURIComponent(slug)}/comments`,
    'POST',
    token,
    { body },
  )
}

export async function deleteComment(
  slug: string,
  commentId: number,
  token: string,
): Promise<void> {
  return requestVoid(`/articles/${encodeURIComponent(slug)}/comments/${commentId}`, 'DELETE', token)
}

export async function getTags(): Promise<TagListResponse> {
  return requestJson<TagListResponse>('/tags', 'GET')
}