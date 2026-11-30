<script setup lang="ts">
import type { Expense } from '../api'

defineProps<{ expense: Expense }>()
defineEmits<{ delete: [id: number] }>()
</script>

<template>
  <div class="expense-item">
    <span class="amount">${{ expense.amount.toFixed(2) }}</span>
    <span class="category">{{ expense.category }}</span>
    <span class="date">{{ expense.date }}</span>
    <span class="description">{{ expense.description }}</span>
    <button @click="$emit('delete', expense.id)">Delete</button>
  </div>
</template>

<style scoped>
.expense-item {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.5rem;
  border-bottom: 1px solid #eee;
}

.amount {
  font-weight: bold;
  min-width: 6rem;
}

.category {
  min-width: 8rem;
}

.date {
  min-width: 10rem;
  color: #666;
}

.description {
  flex: 1;
}

button {
  padding: 0.25rem 0.75rem;
  cursor: pointer;
}
</style>