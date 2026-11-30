<script setup lang="ts">
import type { Expense } from '../api'
import ExpenseItem from './ExpenseItem.vue'

defineProps<{ expenses: Expense[] }>()
defineEmits<{ delete: [id: number] }>()
</script>

<template>
  <div class="expense-list">
    <div v-if="expenses.length === 0">No expenses found.</div>
    <ExpenseItem
      v-for="e in expenses"
      :key="e.id"
      :expense="e"
      @delete="$emit('delete', $event)"
    />
  </div>
</template>

<style scoped>
.expense-list {
  display: flex;
  flex-direction: column;
}
</style>