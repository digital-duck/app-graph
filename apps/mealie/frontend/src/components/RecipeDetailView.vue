<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getRecipe } from '../api'
import type { Recipe } from '../api'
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
  <div class="recipe-detail">
    <div class="actions">
      <button type="button" @click="emit('back')">Back</button>
      <button type="button" @click="emit('edit', props.slug)">Edit</button>
    </div>

    <p v-if="recipe === null">Loading...</p>

    <article v-else>
      <h2>{{ recipe.name }}</h2>
      <p v-if="recipe.description">{{ recipe.description }}</p>

      <section>
        <h3>Tags</h3>
        <ul class="chips">
          <li v-for="tag in recipe.tags" :key="tag.id">{{ tag.name }}</li>
        </ul>
      </section>

      <section>
        <h3>Categories</h3>
        <ul class="chips">
          <li v-for="category in recipe.recipe_category" :key="category.id">{{ category.name }}</li>
        </ul>
      </section>

      <section>
        <h3>Ingredients</h3>
        <RecipeIngredientList :ingredients="recipe.recipe_ingredient" />
      </section>

      <section>
        <h3>Steps</h3>
        <ol>
          <li v-for="(step, index) in recipe.recipe_instructions" :key="step.id ?? index">
            {{ step.text }}
          </li>
        </ol>
      </section>

      <section>
        <h3>Notes</h3>
        <ul>
          <li v-for="(note, index) in recipe.notes" :key="index">
            <strong>{{ note.title }}</strong>
            <p>{{ note.text }}</p>
          </li>
        </ul>
      </section>
    </article>
  </div>
</template>

<style scoped>
.actions {
  display: flex;
  gap: 0.5rem;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0;
  list-style: none;
}

.chips li {
  padding: 0.125rem 0.5rem;
  border: 1px solid currentColor;
  border-radius: 999px;
}
</style>