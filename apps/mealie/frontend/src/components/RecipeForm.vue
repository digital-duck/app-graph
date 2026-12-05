<!-- src/components/RecipeForm.vue -->
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { createRecipe, updateRecipe } from '../api'
import type { Recipe, RecipeIngredient } from '../api'

const props = defineProps<{
  recipe: Recipe | null
}>()

const emit = defineEmits<{
  saved: [slug: string]
  cancelled: []
}>()

const emptyIngredient = () => ({ quantity: '', unit: '', food: '', note: '' })

const name = ref<string>('')
const description = ref<string>('')
const newIngredient = ref<{ quantity: string; unit: string; food: string; note: string }>(emptyIngredient())
const ingredients = ref<RecipeIngredient[]>([])
const steps = ref<Array<{ title: string; text: string }>>([])

onMounted(() => {
  if (!props.recipe) return
  name.value = props.recipe.name
  description.value = props.recipe.description ?? ''
  ingredients.value = props.recipe.recipe_ingredient.map((ingredient) => ({ ...ingredient }))
  steps.value = props.recipe.recipe_instructions.map(({ title, text }) => ({ title, text }))
})

function addIngredient(): void {
  const quantityText = newIngredient.value.quantity.trim()
  const quantity = quantityText ? Number(quantityText) : null
  // The API only stores numeric quantities, so reject text such as "1/2" rather than silently dropping it
  if (quantity !== null && !Number.isFinite(quantity)) {
    alert('Quantity must be a number')
    return
  }
  const unit = newIngredient.value.unit.trim() || null
  const food = newIngredient.value.food.trim() || null
  const note = newIngredient.value.note.trim() || null
  const measure = [quantity, unit, food].filter((part) => part !== null).join(' ')
  const display = [measure, note ? `(${note})` : ''].filter(Boolean).join(' ')
  ingredients.value.push({ quantity, unit, food, note, display })
  newIngredient.value = emptyIngredient()
}

function removeIngredient(index: number): void {
  ingredients.value.splice(index, 1)
}

function addStep(): void {
  steps.value.push({ title: '', text: '' })
}

function removeStep(index: number): void {
  steps.value.splice(index, 1)
}

function editedFields(): Partial<Recipe> {
  return {
    name: name.value,
    description: description.value,
    recipe_ingredient: ingredients.value,
    recipe_instructions: steps.value,
  }
}

async function saveNewRecipe(): Promise<string> {
  const slug = await createRecipe(name.value)
  if (description.value || ingredients.value.length || steps.value.length) {
    await updateRecipe(slug, { slug, ...editedFields() })
  }
  return slug
}

async function saveExistingRecipe(recipe: Recipe): Promise<string> {
  const result = await updateRecipe(recipe.slug, { ...recipe, ...editedFields() })
  return result.slug
}

async function submit(): Promise<void> {
  if (!name.value.trim()) {
    alert('Name is required')
    return
  }
  try {
    const slug = props.recipe ? await saveExistingRecipe(props.recipe) : await saveNewRecipe()
    emit('saved', slug)
  } catch (error) {
    alert(`Failed to save recipe: ${error instanceof Error ? error.message : String(error)}`)
  }
}
</script>

<template>
  <form @submit.prevent="submit">
    <div class="field">
      <label>Name</label>
      <input v-model="name" type="text" required />
    </div>
    <div class="field">
      <label>Description</label>
      <textarea v-model="description" rows="3" />
    </div>

    <section class="ingredients">
      <h3>Ingredients</h3>
      <div v-for="(ingredient, index) in ingredients" :key="index" class="ingredient-row">
        <span>
          {{ ingredient.quantity }} {{ ingredient.unit }} {{ ingredient.food }}
          <template v-if="ingredient.note">({{ ingredient.note }})</template>
        </span>
        <button type="button" @click="removeIngredient(index)">Remove</button>
      </div>
      <div class="new-ingredient">
        <input v-model="newIngredient.quantity" placeholder="Quantity" />
        <input v-model="newIngredient.unit" placeholder="Unit" />
        <input v-model="newIngredient.food" placeholder="Food" />
        <input v-model="newIngredient.note" placeholder="Note" />
        <button type="button" @click="addIngredient">Add ingredient</button>
      </div>
    </section>

    <section class="steps">
      <h3>Steps</h3>
      <div v-for="(step, index) in steps" :key="index" class="step-row">
        <input v-model="step.title" :placeholder="`Step ${index + 1} title`" />
        <textarea v-model="step.text" :placeholder="`Step ${index + 1} instructions`" />
        <button type="button" @click="removeStep(index)">Remove</button>
      </div>
      <button type="button" @click="addStep">Add step</button>
    </section>

    <div class="actions">
      <button type="submit">{{ recipe ? 'Save' : 'Create' }}</button>
      <button type="button" @click="emit('cancelled')">Cancel</button>
    </div>
  </form>
</template>

<style scoped>
.field,
.step-row {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  margin-bottom: 0.75rem;
}

.ingredient-row {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.25rem;
}

.new-ingredient {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.actions {
  display: flex;
  gap: 0.5rem;
  margin-top: 1rem;
}
</style>