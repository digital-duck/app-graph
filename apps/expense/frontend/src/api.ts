export interface Expense {
  id: number
  amount: number
  category: string
  date: string
  description: string
  created_at: string
}

export interface CategorySummary {
  category: string
  total: number
  count: number
}

export interface ExpenseSummary {
  total: number
  by_category: CategorySummary[]
}

export interface ExpenseCreate {
  amount: number
  category: string
  date: string
  description?: string
}

interface ExpenseFilterParams {
  category?: string
  start_date?: string
  end_date?: string
}

const BASE_URL = `${import.meta.env.VITE_API_BASE_URL}/expenses`

function buildQueryString(params?: ExpenseFilterParams): string {
  if (!params) return ''
  const searchParams = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) {
      searchParams.append(key, value)
    }
  }
  const query = searchParams.toString()
  return query ? `?${query}` : ''
}

export async function getExpenses(params?: ExpenseFilterParams): Promise<Expense[]> {
  const response = await fetch(`${BASE_URL}${buildQueryString(params)}`)
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json() as Promise<Expense[]>
}

export async function createExpense(data: ExpenseCreate): Promise<Expense> {
  const response = await fetch(BASE_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json() as Promise<Expense>
}

export async function deleteExpense(id: number): Promise<void> {
  const response = await fetch(`${BASE_URL}/${id}`, { method: 'DELETE' })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
}

export async function getSummary(params?: ExpenseFilterParams): Promise<ExpenseSummary> {
  const response = await fetch(`${BASE_URL}/summary${buildQueryString(params)}`)
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json() as Promise<ExpenseSummary>
}