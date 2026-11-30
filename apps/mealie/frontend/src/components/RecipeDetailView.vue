<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getRecipe, type Recipe } from '../api'
import RecipeIngredientList from './RecipeIngredientList.vue'

const props = defineProps<{
  slug: string
}>()

const emit = defineEmits<{
  back: []
  edit: [slug: string]
}>()

const recipe = ref<Recipe | null>(null)

onMounted(async () => {
  recipe.value = await getRecipe(props.slug)
})
</script>

<template>
  <div v-if="recipe === null">Loading...</div>
  <div v-else>
    <div class="actions">
      <button @click="emit('back')">Back</button>
      <button @click="emit('edit', props.slug)">Edit</button>
    </div>
    <h1>{{ recipe.name }}</h1>
    <p v-if="recipe.description">{{ recipe.description }}</p>
    <div v-if="recipe.tags.length > 0" class="tags">
      <span v-for="tag in recipe.tags" :key="tag.id" class="tag">{{ tag.name }}</span>
    </div>
    <div v-if="recipe.recipe_category.length > 0" class="categories">
      <span v-for="cat in recipe.recipe_category" :key="cat.id" class="category">{{ cat.name }}</span>
    </div>
    <section>
      <h2>Ingredients</h2>
      <RecipeIngredientList :ingredients="recipe.recipe_ingredient" />
    </section>
    <section v-if="recipe.recipe_instructions.length > 0">
      <h2>Steps</h2>
      <ol>
        <li v-for="step in recipe.recipe_instructions" :key="step.id">{{ step.text }}</li>
      </ol>
    </section>
    <section v-if="recipe.notes.length > 0">
      <h2>Notes</h2>
      <div v-for="(note, idx) in recipe.notes" :key="idx" class="note">
        <h3 v-if="note.title">{{ note.title }}</h3>
        <p>{{ note.text }}</p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.actions {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}
.tags, .categories {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}
.tag, .category {
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  background: #eee;
  font-size: 0.875rem;
}
</style>