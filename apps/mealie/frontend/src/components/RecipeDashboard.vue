<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { deleteRecipe, getCategories, getRecipe, getRecipes, getTags } from '../api'
import type { Recipe, RecipeCategory, RecipeSummary, RecipeTag } from '../api'
import OrganizerFilter from './OrganizerFilter.vue'
import RecipeDetailView from './RecipeDetailView.vue'
import RecipeForm from './RecipeForm.vue'
import RecipeList from './RecipeList.vue'

const recipes = ref<RecipeSummary[]>([])
const tags = ref<RecipeTag[]>([])
const categories = ref<RecipeCategory[]>([])
const selectedTag = ref<string>('')
const selectedCategory = ref<string>('')
const view = ref<'list' | 'detail' | 'form'>('list')
const activeSlug = ref<string | null>(null)
const editRecipe = ref<Recipe | null>(null)

async function loadData(): Promise<void> {
  recipes.value = (
    await getRecipes({
      tags: selectedTag.value || undefined,
      categories: selectedCategory.value || undefined,
    })
  ).items
  tags.value = await getTags()
  categories.value = await getCategories()
}

function handleCardClick(slug: string): void {
  activeSlug.value = slug
  view.value = 'detail'
  editRecipe.value = null
}

async function handleCardDelete(slug: string): Promise<void> {
  await deleteRecipe(slug)
  await loadData()
}

function handleCreateClick(): void {
  editRecipe.value = null
  activeSlug.value = null
  view.value = 'form'
}

async function handleEditClick(slug: string): Promise<void> {
  editRecipe.value = await getRecipe(slug)
  view.value = 'form'
}

async function handleFormSaved(slug: string): Promise<void> {
  view.value = 'detail'
  activeSlug.value = slug
  await loadData()
}

function handleFormCancelled(): void {
  view.value = activeSlug.value ? 'detail' : 'list'
}

function handleBack(): void {
  view.value = 'list'
  activeSlug.value = null
}

onMounted(loadData)

watch([selectedTag, selectedCategory], () => loadData())
</script>

<template>
  <div class="recipe-dashboard">
    <div class="toolbar">
      <OrganizerFilter v-model="selectedTag" :options="tags" label="Filter by Tag" />
      <OrganizerFilter v-model="selectedCategory" :options="categories" label="Filter by Category" />
      <button type="button" @click="handleCreateClick">New Recipe</button>
    </div>

    <RecipeList
      v-if="view === 'list'"
      :recipes="recipes"
      @click="handleCardClick"
      @delete="handleCardDelete"
    />

    <RecipeDetailView
      v-if="view === 'detail' && activeSlug"
      :slug="activeSlug"
      @back="handleBack"
      @edit="handleEditClick"
    />

    <!-- RecipeForm copies its prop only on mount, so switching from edit to create must remount it -->
    <RecipeForm
      v-if="view === 'form'"
      :key="editRecipe?.slug ?? ''"
      :recipe="editRecipe"
      @saved="handleFormSaved"
      @cancelled="handleFormCancelled"
    />
  </div>
</template>

<style scoped>
.recipe-dashboard {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
</style>