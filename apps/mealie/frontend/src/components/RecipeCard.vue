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
  <div>
    <h3 @click="$emit('click', recipe.slug)">{{ recipe.name }}</h3>
    <p v-if="recipe.description">{{ recipe.description }}</p>
    <span v-for="tag in recipe.tags" :key="tag.id">{{ tag.name }}</span>
    <button @click.stop="$emit('delete', recipe.slug)">Delete</button>
  </div>
</template>

<style scoped>
</style>