// src/api.ts

export type UUID = string

export interface RecipeTag      { id: UUID; slug: string; name: string }
export interface RecipeCategory { id: UUID; slug: string; name: string }
export interface RecipeTool     { id: UUID; slug: string; name: string; on_hand: boolean }
export interface RecipeIngredient { quantity: number | null; unit: string | null; food: string | null; note: string | null; display: string }
export interface RecipeStep     { id: UUID; title: string; text: string }
export interface RecipeNote     { title: string; text: string }
export interface Nutrition      { calories?: string; fatContent?: string; proteinContent?: string }
export interface RecipeSummary  { slug: string; name: string; description?: string; tags: RecipeTag[]; recipe_category: RecipeCategory[]; tools: RecipeTool[] }
export interface Recipe extends RecipeSummary {
  recipe_ingredient: RecipeIngredient[]
  recipe_instructions: RecipeStep[]
  notes: RecipeNote[]
  nutrition?: Nutrition
}
export interface PaginationResponse<T> { page: number; per_page: number; total: number; total_pages: number; items: T[] }
export interface TagSave      { name: string; slug?: string }
export interface CategorySave { name: string; slug?: string }
export interface ToolSave     { name: string; slug?: string; on_hand?: boolean }

const BASE_URL = import.meta.env.VITE_API_BASE_URL

async function checkOk(response: Response): Promise<Response> {
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response
}

function jsonHeaders(): HeadersInit {
  return { 'Content-Type': 'application/json' }
}

export async function getRecipes(params?: { page?: number; per_page?: number; tags?: string; categories?: string }): Promise<PaginationResponse<RecipeSummary>> {
  const query = new URLSearchParams()
  if (params?.page !== undefined) query.set('page', String(params.page))
  if (params?.per_page !== undefined) query.set('per_page', String(params.per_page))
  if (params?.tags !== undefined) query.set('tags', params.tags)
  if (params?.categories !== undefined) query.set('categories', params.categories)
  const qs = query.toString()
  const response = await fetch(`${BASE_URL}/recipes${qs ? `?${qs}` : ''}`)
  await checkOk(response)
  return response.json()
}

export async function getRecipe(slug: string): Promise<Recipe> {
  const response = await fetch(`${BASE_URL}/recipes/${slug}`)
  await checkOk(response)
  return response.json()
}

export async function createRecipe(name: string): Promise<string> {
  const response = await fetch(`${BASE_URL}/recipes`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ name }),
  })
  await checkOk(response)
  // server returns plain text slug, not a JSON object
  return response.text()
}

export async function updateRecipe(slug: string, data: Partial<Recipe>): Promise<Recipe> {
  const response = await fetch(`${BASE_URL}/recipes/${slug}`, {
    method: 'PUT',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  })
  await checkOk(response)
  return response.json()
}

export async function deleteRecipe(slug: string): Promise<Recipe> {
  const response = await fetch(`${BASE_URL}/recipes/${slug}`, { method: 'DELETE' })
  await checkOk(response)
  return response.json()
}

export async function getTags(): Promise<RecipeTag[]> {
  const response = await fetch(`${BASE_URL}/tags`)
  await checkOk(response)
  return response.json()
}

export async function createTag(item: TagSave): Promise<RecipeTag> {
  const response = await fetch(`${BASE_URL}/tags`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(item),
  })
  await checkOk(response)
  return response.json()
}

export async function deleteTag(slug: string): Promise<RecipeTag> {
  const response = await fetch(`${BASE_URL}/tags/${slug}`, { method: 'DELETE' })
  await checkOk(response)
  return response.json()
}

export async function getCategories(): Promise<RecipeCategory[]> {
  const response = await fetch(`${BASE_URL}/categories`)
  await checkOk(response)
  return response.json()
}

export async function createCategory(item: CategorySave): Promise<RecipeCategory> {
  const response = await fetch(`${BASE_URL}/categories`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(item),
  })
  await checkOk(response)
  return response.json()
}

export async function deleteCategory(slug: string): Promise<RecipeCategory> {
  const response = await fetch(`${BASE_URL}/categories/${slug}`, { method: 'DELETE' })
  await checkOk(response)
  return response.json()
}

export async function getTools(): Promise<RecipeTool[]> {
  const response = await fetch(`${BASE_URL}/tools`)
  await checkOk(response)
  return response.json()
}

export async function createTool(item: ToolSave): Promise<RecipeTool> {
  const response = await fetch(`${BASE_URL}/tools`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(item),
  })
  await checkOk(response)
  return response.json()
}

export async function deleteTool(slug: string): Promise<RecipeTool> {
  const response = await fetch(`${BASE_URL}/tools/${slug}`, { method: 'DELETE' })
  await checkOk(response)
  return response.json()
}