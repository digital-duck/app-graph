<script setup lang="ts">
import type { Card, KanbanStatus } from '../api'
import StatusSelect from './StatusSelect.vue'

defineProps<{
  card: Card
}>()

defineEmits<{
  move: [id: number, status: KanbanStatus]
  delete: [id: number]
}>()

const ALL_STATUSES: KanbanStatus[] = ['backlog', 'in_progress', 'done']
</script>

<template>
  <div class="kanban-card">
    <strong>{{ card.title }}</strong>
    <p v-if="card.description">{{ card.description }}</p>
    <StatusSelect
      :modelValue="card.status"
      :statuses="ALL_STATUSES"
      @update:modelValue="$emit('move', card.id, $event)"
    />
    <button @click="$emit('delete', card.id)">Delete</button>
  </div>
</template>

<style scoped>
.kanban-card {
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 6px;
  background: #fff;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

strong {
  font-size: 1rem;
}

p {
  margin: 0;
  color: #555;
  font-size: 0.875rem;
}

button {
  align-self: flex-start;
  padding: 0.25rem 0.75rem;
  border: 1px solid #e55;
  border-radius: 4px;
  background: #fff;
  color: #e55;
  cursor: pointer;
}

button:hover {
  background: #e55;
  color: #fff;
}
</style>