const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ""

export type KanbanStatus = "backlog" | "in_progress" | "done"

export interface Card {
  id: number
  title: string
  description: string
  status: KanbanStatus
  position: number
  created_at: string
}

export interface CardCreate {
  title: string
  description?: string
  status?: KanbanStatus
}

export interface MoveRequest {
  status: KanbanStatus
}

export interface BoardView {
  backlog: Card[]
  in_progress: Card[]
  done: Card[]
}

async function checkOk(response: Response): Promise<Response> {
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response
}

export async function getBoard(): Promise<BoardView> {
  const response = await fetch(`${BASE_URL}/board`)
  await checkOk(response)
  return response.json()
}

export async function getCards(): Promise<Card[]> {
  const response = await fetch(`${BASE_URL}/cards`)
  await checkOk(response)
  return response.json()
}

export async function createCard(data: CardCreate): Promise<Card> {
  const response = await fetch(`${BASE_URL}/cards`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  })
  await checkOk(response)
  return response.json()
}

export async function moveCard(id: number, req: MoveRequest): Promise<Card> {
  const response = await fetch(`${BASE_URL}/cards/${id}/move`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  })
  await checkOk(response)
  return response.json()
}

export async function deleteCard(id: number): Promise<void> {
  const response = await fetch(`${BASE_URL}/cards/${id}`, { method: "DELETE" })
  await checkOk(response)
}