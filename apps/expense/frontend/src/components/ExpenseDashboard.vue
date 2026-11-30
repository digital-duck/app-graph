<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { getExpenses, getSummary, deleteExpense, type Expense, type ExpenseSummary } from '../api'
import CategoryFilter from './CategoryFilter.vue'
import ExpenseForm from './ExpenseForm.vue'
import ExpenseList from './ExpenseList.vue'
import SummaryView from './SummaryView.vue'

const expenses = ref<Expense[]>([])
const summary = ref<ExpenseSummary | null>(null)
const selectedCategory = ref('')

const categories = computed(() =>
  [...new Set(expenses.value.map(e => e.category))].sort()
)

async function loadData(): Promise<void> {
  const params = selectedCategory.value ? { category: selectedCategory.value } : undefined
  ;[expenses.value, summary.value] = await Promise.all([
    getExpenses(params),
    getSummary(params),
  ])
}

function handleCreate(_expense: Expense): void {
  loadData()
}

async function handleDelete(id: number): Promise<void> {
  await deleteExpense(id)
  await loadData()
}

watch(selectedCategory, () => loadData())
onMounted(() => loadData())
</script>

<template>
  <div class="dashboard">
    <CategoryFilter v-model="selectedCategory" :categories="categories" />
    <ExpenseForm @created="handleCreate" />
    <ExpenseList :expenses="expenses" @delete="handleDelete" />
    <SummaryView :summary="summary" />
  </div>
</template>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}
</style>