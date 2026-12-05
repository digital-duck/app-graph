<script setup lang="ts">
import type { RecipeSummary } from '../api'
import RecipeCard from './RecipeCard.vue'

defineProps<{
  recipes: RecipeSummary[]
}>()

defineEmits<{
  click: [slug: string]
  delete: [slug: string]
}>()
</script>

<template>
  <div v-if="recipes.length === 0" class="empty-state">No recipes found.</div>
  <div v-for="recipe in recipes" :key="recipe.slug" class="recipe-list-entry">
    <RecipeCard
      :recipe="recipe"
      @click="$emit('click', $event)"
      @delete="$emit('delete', $event)"
    />
  </div>
</template>

<style scoped>
.empty-state {
  padding: 1rem;
  color: #555;
}

.recipe-list-entry {
  margin-bottom: 0.75rem;
}
</style>