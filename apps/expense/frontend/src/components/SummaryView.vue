<script setup lang="ts">
import type { ExpenseSummary } from '../api'

defineProps<{
  summary: ExpenseSummary | null
}>()
</script>

<template>
  <div v-if="summary === null">Loading summary...</div>
  <div v-else>
    <div>Total: ${{ summary.total.toFixed(2) }}</div>
    <table>
      <thead>
        <tr>
          <th>Category</th>
          <th>Total</th>
          <th>Count</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in summary.by_category" :key="item.category">
          <td>{{ item.category }}</td>
          <td>{{ item.total.toFixed(2) }}</td>
          <td>{{ item.count }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
table {
  width: 100%;
  border-collapse: collapse;
}
th, td {
  text-align: left;
  padding: 0.5rem;
  border-bottom: 1px solid #e2e8f0;
}
</style>