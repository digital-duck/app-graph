<script setup lang="ts">
import type { RecipeIngredient } from '../api'

defineProps<{
  ingredients: RecipeIngredient[]
}>()
</script>

<template>
  <ul>
    <li v-for="(ing, idx) in ingredients" :key="idx">
      <span v-if="ing.quantity">{{ ing.quantity }}</span>
      <span v-if="ing.unit">{{ ing.unit }}</span>
      <span v-if="ing.food">{{ ing.food }}</span>
      <span v-if="ing.note">({{ ing.note }})</span>
      <span v-if="!ing.quantity && !ing.food">{{ ing.display }}</span>
    </li>
  </ul>
  <p v-if="ingredients.length === 0">No ingredients.</p>
</template>

<style scoped>
/* Vue's template compiler strips the newlines between spans, so spacing has to come from CSS */
li span + span {
  margin-left: 0.25rem;
}
</style>