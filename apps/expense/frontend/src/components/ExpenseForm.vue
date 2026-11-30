<script setup lang="ts">
import { ref } from 'vue'
import { createExpense, type Expense } from '../api'

const emit = defineEmits<{
  created: [expense: Expense]
}>()

const today = new Date().toISOString().split('T')[0]

const amount = ref(0)
const category = ref('')
const date = ref(today)
const description = ref('')

async function handleSubmit() {
  try {
    const result = await createExpense({
      amount: amount.value,
      category: category.value,
      date: date.value,
      description: description.value,
    })
    emit('created', result)
    amount.value = 0
    category.value = ''
    description.value = ''
  } catch (err) {
    alert(err instanceof Error ? err.message : String(err))
  }
}
</script>

<template>
  <form @submit.prevent="handleSubmit">
    <div>
      <label for="amount">Amount</label>
      <input
        id="amount"
        v-model.number="amount"
        type="number"
        step="0.01"
        min="0.01"
        required
      />
    </div>
    <div>
      <label for="category">Category</label>
      <input
        id="category"
        v-model="category"
        type="text"
        required
      />
    </div>
    <div>
      <label for="date">Date</label>
      <input
        id="date"
        v-model="date"
        type="date"
        required
      />
    </div>
    <div>
      <label for="description">Description</label>
      <input
        id="description"
        v-model="description"
        type="text"
      />
    </div>
    <button type="submit">Add Expense</button>
  </form>
</template>

<style scoped>
form {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

div {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}
</style>