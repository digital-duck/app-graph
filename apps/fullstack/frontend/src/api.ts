const BASE = "/api/v1"

export interface UserPublic {
  id: string; email: string; is_active: boolean; is_superuser: boolean;
  full_name?: string; created_at?: string
}
export interface ItemPublic {
  id: string; title: string; description?: string; owner_id: string; created_at?: string
}
export interface ItemsPublic { data: ItemPublic[]; count: number }
export interface Token { access_token: string; token_type: string }
export interface Message { message: string }

async function checkOk(res: Response): Promise<Response> {
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res
}

function bearer(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` }
}

export async function loginForToken(email: string, password: string): Promise<Token> {
  const res = await fetch(`${BASE}/login/access-token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `username=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}`,
  })
  return (await checkOk(res)).json()
}

export async function getMe(token: string): Promise<UserPublic> {
  const res = await fetch(`${BASE}/users/me`, { headers: bearer(token) })
  return (await checkOk(res)).json()
}

export async function getItems(token: string, skip?: number, limit?: number): Promise<ItemsPublic> {
  const params = new URLSearchParams()
  if (skip !== undefined) params.set("skip", String(skip))
  if (limit !== undefined) params.set("limit", String(limit))
  const query = params.size ? `?${params}` : ""
  const res = await fetch(`${BASE}/items/${query}`, { headers: bearer(token) })
  return (await checkOk(res)).json()
}

export async function createItem(token: string, title: string, description?: string): Promise<ItemPublic> {
  const res = await fetch(`${BASE}/items/`, {
    method: "POST",
    headers: { ...bearer(token), "Content-Type": "application/json" },
    body: JSON.stringify({ title, description }),
  })
  return (await checkOk(res)).json()
}

export async function updateItem(token: string, id: string, data: { title?: string; description?: string }): Promise<ItemPublic> {
  const res = await fetch(`${BASE}/items/${id}`, {
    method: "PUT",
    headers: { ...bearer(token), "Content-Type": "application/json" },
    body: JSON.stringify(data),
  })
  return (await checkOk(res)).json()
}

export async function deleteItem(token: string, id: string): Promise<Message> {
  const res = await fetch(`${BASE}/items/${id}`, {
    method: "DELETE",
    headers: bearer(token),
  })
  return (await checkOk(res)).json()
}