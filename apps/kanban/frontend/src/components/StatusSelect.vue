<script setup lang="ts">
import type { KanbanStatus } from '../api'

defineProps<{
  modelValue: KanbanStatus
  statuses: KanbanStatus[]
}>()

defineEmits<{
  'update:modelValue': [value: KanbanStatus]
}>()

function formatStatus(status: KanbanStatus): string {
  return status
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}
</script>

<template>
  <select
    :value="modelValue"
    @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value as KanbanStatus)"
  >
    <option v-for="s in statuses" :key="s" :value="s">{{ formatStatus(s) }}</option>
  </select>
</template>

<style scoped>
select {
  padding: 0.25rem 0.5rem;
  border: 1px solid #ccc;
  border-radius: 4px;
  background-color: #fff;
  cursor: pointer;
}
</style>