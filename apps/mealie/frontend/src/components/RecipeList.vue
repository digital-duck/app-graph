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
  <div v-if="recipes.length === 0">No recipes found.</div>
  <div v-for="recipe in recipes" :key="recipe.slug">
    <RecipeCard
      :recipe="recipe"
      @click="$emit('click', $event)"
      @delete="$emit('delete', $event)"
    />
  </div>
</template>

<style scoped>
</style>