<script setup lang="ts">
import type { Card, KanbanStatus } from '../api'
import KanbanCard from './KanbanCard.vue'

defineProps<{
  title: string
  status: KanbanStatus
  cards: Card[]
}>()

defineEmits<{
  move: [id: number, status: KanbanStatus]
  delete: [id: number]
}>()
</script>

<template>
  <div class="kanban-column">
    <h3>{{ title }} ({{ cards.length }})</h3>
    <div v-if="cards.length === 0" class="empty">No cards.</div>
    <KanbanCard
      v-for="card in cards"
      :key="card.id"
      :card="card"
      @move="(id, status) => $emit('move', id, status)"
      @delete="$emit('delete', $event)"
    />
  </div>
</template>

<style scoped>
.kanban-column {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 260px;
  background: #f4f5f7;
  border-radius: 8px;
  padding: 1rem;
}

h3 {
  margin: 0;
  font-size: 1rem;
  font-weight: 600;
  color: #333;
}

.empty {
  color: #999;
  font-size: 0.875rem;
}
</style>