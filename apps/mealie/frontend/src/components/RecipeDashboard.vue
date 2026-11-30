<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import {
  getRecipes, getRecipe, deleteRecipe, getTags, getCategories,
  type Recipe, type RecipeSummary, type RecipeTag, type RecipeCategory,
} from '../api'
import OrganizerFilter from './OrganizerFilter.vue'
import RecipeList from './RecipeList.vue'
import RecipeDetailView from './RecipeDetailView.vue'
import RecipeForm from './RecipeForm.vue'

const recipes = ref<RecipeSummary[]>([])
const tags = ref<RecipeTag[]>([])
const categories = ref<RecipeCategory[]>([])
const selectedTag = ref('')
const selectedCategory = ref('')
const view = ref<'list' | 'detail' | 'form'>('list')
const activeSlug = ref<string | null>(null)
const editRecipe = ref<Recipe | null>(null)

async function loadData() {
  recipes.value = (await getRecipes({
    tags: selectedTag.value || undefined,
    categories: selectedCategory.value || undefined,
  })).items
  tags.value = await getTags()
  categories.value = await getCategories()
}

watch([selectedTag, selectedCategory], () => loadData())

onMounted(() => loadData())

function handleCardClick(slug: string) {
  activeSlug.value = slug
  view.value = 'detail'
  editRecipe.value = null
}

async function handleCardDelete(slug: string) {
  await deleteRecipe(slug)
  await loadData()
}

function handleCreateClick() {
  editRecipe.value = null
  activeSlug.value = null
  view.value = 'form'
}

async function handleEditClick(slug: string) {
  editRecipe.value = await getRecipe(slug)
  view.value = 'form'
}

async function handleFormSaved(slug: string) {
  view.value = 'detail'
  activeSlug.value = slug
  await loadData()
}

function handleFormCancelled() {
  view.value = activeSlug.value ? 'detail' : 'list'
}

function handleBack() {
  view.value = 'list'
  activeSlug.value = null
}
</script>

<template>
  <div class="dashboard">
    <div class="toolbar">
      <OrganizerFilter v-model="selectedTag" :options="tags" label="Filter by Tag" />
      <OrganizerFilter v-model="selectedCategory" :options="categories" label="Filter by Category" />
      <button @click="handleCreateClick">New Recipe</button>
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

    <RecipeForm
      v-if="view === 'form'"
      :recipe="editRecipe"
      @saved="handleFormSaved"
      @cancelled="handleFormCancelled"
    />
  </div>
</template>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1rem;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

button {
  padding: 0.375rem 0.75rem;
  border: 1px solid #ced4da;
  border-radius: 0.25rem;
  background: #fff;
  font-size: 1rem;
  cursor: pointer;
}
</style>