<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { createRecipe, updateRecipe } from '../api'
import type { Recipe, RecipeIngredient } from '../api'

const props = defineProps<{
  recipe: Recipe | null
}>()

const emit = defineEmits<{
  saved: [slug: string]
  cancelled: []
}>()

const name = ref('')
const description = ref('')
const newIngredient = ref({ quantity: '', unit: '', food: '', note: '' })
const ingredients = ref<RecipeIngredient[]>([])
const steps = ref<Array<{ title: string; text: string }>>([])

onMounted(() => {
  if (props.recipe) {
    name.value = props.recipe.name
    description.value = props.recipe.description ?? ''
    ingredients.value = props.recipe.recipe_ingredient.map(i => ({ ...i }))
    steps.value = props.recipe.recipe_instructions.map(s => ({ title: s.title, text: s.text }))
  }
})

function addIngredient() {
  const { quantity, unit, food, note } = newIngredient.value
  ingredients.value.push({
    quantity: quantity ? Number(quantity) : null,
    unit: unit || null,
    food: food || null,
    note: note || null,
    display: [quantity, unit, food].filter(Boolean).join(' '),
  })
  newIngredient.value = { quantity: '', unit: '', food: '', note: '' }
}

function addStep() {
  steps.value.push({ title: '', text: '' })
}

function removeIngredient(index: number) {
  ingredients.value.splice(index, 1)
}

function removeStep(index: number) {
  steps.value.splice(index, 1)
}

async function submit() {
  if (!name.value.trim()) {
    alert('Name is required')
    return
  }

  if (props.recipe === null) {
    const slug = await createRecipe(name.value)
    emit('saved', slug)
  } else {
    const result = await updateRecipe(props.recipe.slug, {
      name: name.value,
      description: description.value,
      recipe_ingredient: ingredients.value,
      recipe_instructions: steps.value.map((s, i) => ({ id: String(i), ...s })),
    })
    emit('saved', result.slug)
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
      <div v-for="(ing, i) in ingredients" :key="i" class="ingredient-row">
        <span>{{ ing.quantity }} {{ ing.unit }} {{ ing.food }}<template v-if="ing.note"> ({{ ing.note }})</template></span>
        <button type="button" @click="removeIngredient(i)">Remove</button>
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
      <div v-for="(step, i) in steps" :key="i" class="step-row">
        <input v-model="step.title" :placeholder="`Step ${i + 1} title`" />
        <textarea v-model="step.text" :placeholder="`Step ${i + 1} instructions`" rows="3" />
        <button type="button" @click="removeStep(i)">Remove</button>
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
form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.field label {
  font-weight: 600;
}

input,
textarea {
  padding: 0.4rem 0.6rem;
  border: 1px solid #ccc;
  border-radius: 4px;
}

.ingredient-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.25rem;
}

.new-ingredient {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin-top: 0.5rem;
}

.step-row {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  margin-bottom: 0.75rem;
  padding: 0.5rem;
  border: 1px solid #eee;
  border-radius: 4px;
}

.actions {
  display: flex;
  gap: 0.5rem;
}

button {
  padding: 0.4rem 0.8rem;
  cursor: pointer;
  border: 1px solid #ccc;
  border-radius: 4px;
  background: #fff;
}

button[type='submit'] {
  background: #3b82f6;
  color: #fff;
  border-color: #3b82f6;
}
</style>