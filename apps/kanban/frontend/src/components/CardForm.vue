<script setup lang="ts">
import { ref } from 'vue'
import { createCard, type Card } from '../api'

const emit = defineEmits<{
  created: [card: Card]
}>()

const title = ref('')
const description = ref('')

async function handleSubmit() {
  try {
    const result = await createCard({ title: title.value, description: description.value })
    emit('created', result)
    title.value = ''
    description.value = ''
  } catch (err) {
    alert(err instanceof Error ? err.message : String(err))
  }
}
</script>

<template>
  <form @submit.prevent="handleSubmit">
    <input
      v-model="title"
      type="text"
      required
      placeholder="Title"
    />
    <textarea
      v-model="description"
      placeholder="Description"
    />
    <button type="submit">Add Card</button>
  </form>
</template>

<style scoped>
form {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
</style>