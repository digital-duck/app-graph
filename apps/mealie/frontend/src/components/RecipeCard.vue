<script setup lang="ts">
import type { RecipeSummary } from '../api'

defineProps<{
  recipe: RecipeSummary
}>()

defineEmits<{
  click: [slug: string]
  delete: [slug: string]
}>()
</script>

<template>
  <div class="recipe-card" @click="$emit('click', recipe.slug)">
    <h3 class="recipe-name">{{ recipe.name }}</h3>
    <p v-if="recipe.description" class="recipe-description">{{ recipe.description }}</p>
    <span v-for="tag in recipe.tags" :key="tag.id" class="tag-chip">{{ tag.name }}</span>
    <button type="button" class="delete-button" @click.stop="$emit('delete', recipe.slug)">
      Delete
    </button>
  </div>
</template>

<style scoped>
.recipe-card {
  padding: 1rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  cursor: pointer;
}

.recipe-name {
  margin: 0 0 0.5rem;
}

.recipe-description {
  margin: 0 0 0.75rem;
  color: #555;
}

.tag-chip {
  display: inline-block;
  margin: 0 0.375rem 0.375rem 0;
  padding: 0.125rem 0.5rem;
  border-radius: 999px;
  background: #eef2f7;
  font-size: 0.8rem;
}

.delete-button {
  display: block;
  margin-top: 0.5rem;
  cursor: pointer;
}
</style>