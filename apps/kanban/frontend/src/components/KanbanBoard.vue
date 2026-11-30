<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getBoard, moveCard, deleteCard, type Card, type BoardView, type KanbanStatus } from '../api'
import CardForm from './CardForm.vue'
import KanbanColumn from './KanbanColumn.vue'

const board = ref<BoardView | null>(null)

const columns = computed(() => {
  if (!board.value) return []
  return [
    { status: 'backlog' as KanbanStatus,     title: 'Backlog',     cards: board.value.backlog },
    { status: 'in_progress' as KanbanStatus, title: 'In Progress', cards: board.value.in_progress },
    { status: 'done' as KanbanStatus,        title: 'Done',        cards: board.value.done },
  ]
})

async function loadBoard() {
  board.value = await getBoard()
}

async function handleCreate() {
  await loadBoard()
}

async function handleMove(id: number, newStatus: KanbanStatus) {
  await moveCard(id, { status: newStatus })
  await loadBoard()
}

async function handleDelete(id: number) {
  await deleteCard(id)
  await loadBoard()
}

onMounted(loadBoard)
</script>

<template>
  <CardForm @created="handleCreate" />
  <div style="display:flex; gap:1rem;">
    <KanbanColumn
      v-for="col in columns"
      :key="col.status"
      :title="col.title"
      :status="col.status"
      :cards="col.cards"
      @move="handleMove"
      @delete="handleDelete"
    />
  </div>
</template>

<style scoped>
</style>