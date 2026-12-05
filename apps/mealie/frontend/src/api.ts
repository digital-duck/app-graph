// src/api.ts
import { BACKEND_FASTAPI_PORT } from './config'

export type UUID = string

export interface RecipeTag      { id: UUID; slug: string; name: string }
export interface RecipeCategory { id: UUID; slug: string; name: string }
export interface RecipeTool     { id: UUID; slug: string; name: string; on_hand: boolean }
export interface RecipeIngredient { quantity: number | null; unit: string | null; food: string | null; note: string | null; display: string }
export interface RecipeStep     { id?: UUID; title: string; text: string }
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

const BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? `http://localhost:${BACKEND_FASTAPI_PORT}`

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, init)
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return (await response.json()) as T
}

function jsonRequest<T>(method: 'POST' | 'PUT', path: string, body: object): Promise<T> {
  return request<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

function deleteRequest<T>(path: string): Promise<T> {
  return request<T>(path, { method: 'DELETE' })
}

export async function getRecipes(params: { page?: number; per_page?: number; tags?: string; categories?: string } = {}): Promise<PaginationResponse<RecipeSummary>> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) query.set(key, String(value))
  }
  const search = query.toString()
  return request<PaginationResponse<RecipeSummary>>(search ? `/recipes?${search}` : '/recipes')
}

export async function getRecipe(slug: string): Promise<Recipe> {
  return request<Recipe>(`/recipes/${slug}`)
}

export async function createRecipe(name: string): Promise<string> {
  return jsonRequest<string>('POST', '/recipes', { name })
}

export async function updateRecipe(slug: string, data: Partial<Recipe>): Promise<Recipe> {
  return jsonRequest<Recipe>('PUT', `/recipes/${slug}`, data)
}

export async function deleteRecipe(slug: string): Promise<Recipe> {
  return deleteRequest<Recipe>(`/recipes/${slug}`)
}

export async function getTags(): Promise<RecipeTag[]> {
  return request<RecipeTag[]>('/tags')
}

export async function createTag(item: TagSave): Promise<RecipeTag> {
  return jsonRequest<RecipeTag>('POST', '/tags', item)
}

export async function deleteTag(slug: string): Promise<RecipeTag> {
  return deleteRequest<RecipeTag>(`/tags/${slug}`)
}

export async function getCategories(): Promise<RecipeCategory[]> {
  return request<RecipeCategory[]>('/categories')
}

export async function createCategory(item: CategorySave): Promise<RecipeCategory> {
  return jsonRequest<RecipeCategory>('POST', '/categories', item)
}

export async function deleteCategory(slug: string): Promise<RecipeCategory> {
  return deleteRequest<RecipeCategory>(`/categories/${slug}`)
}

export async function getTools(): Promise<RecipeTool[]> {
  return request<RecipeTool[]>('/tools')
}

export async function createTool(item: ToolSave): Promise<RecipeTool> {
  return jsonRequest<RecipeTool>('POST', '/tools', item)
}

export async function deleteTool(slug: string): Promise<RecipeTool> {
  return deleteRequest<RecipeTool>(`/tools/${slug}`)
}