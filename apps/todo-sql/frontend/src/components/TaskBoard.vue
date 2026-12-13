<script setup lang="ts">
import { computed } from 'vue'
import { STATUS_NAMES, STATUSES, type Task, type TaskStatus } from '../tasksApi'
import TaskMeta from './TaskMeta.vue'

const props = defineProps<{ tasks: Task[]; readonly?: boolean }>()

const emit = defineEmits<{
  move: [id: number, status: TaskStatus]
  open: [id: number]
}>()

let draggedId: number | null = null

const columns = computed(() =>
  STATUSES.map((status) => ({
    status,
    name: STATUS_NAMES[status],
    cards: props.tasks
      .filter((task) => task.status === status)
      .sort((a, b) => a.priority - b.priority || a.id - b.id),
  })),
)

function requestMove(id: number, status: TaskStatus) {
  if (props.readonly) return
  const task = props.tasks.find((candidate) => candidate.id === id)
  if (!task || task.status === status) return
  emit('move', id, status)
}

function onDragStart(event: DragEvent, id: number) {
  draggedId = id
  event.dataTransfer?.setData('text/plain', String(id))
}

function onDrop(status: TaskStatus) {
  if (draggedId === null) return
  const id = draggedId
  draggedId = null
  requestMove(id, status)
}

function onStatusChange(event: Event, id: number) {
  requestMove(id, (event.target as HTMLSelectElement).value as TaskStatus)
}
</script>

<template>
  <div class="board">
    <section
      v-for="column in columns"
      :key="column.status"
      class="board-column"
      :data-status="column.status"
      @dragover.prevent
      @drop.prevent="onDrop(column.status)"
    >
      <h3 class="board-heading">
        {{ column.name }}
        <span class="board-count">{{ column.cards.length }}</span>
      </h3>
      <ul class="board-cards">
        <li
          v-for="task in column.cards"
          :key="task.id"
          class="card"
          :draggable="!readonly"
          @dragstart="onDragStart($event, task.id)"
        >
          <button type="button" class="task-open" @click="emit('open', task.id)">
            <span class="task-title">{{ task.title }}</span>
          </button>
          <TaskMeta :task="task" />
          <select
            v-if="!readonly"
            class="card-status"
            :value="task.status"
            @change="onStatusChange($event, task.id)"
          >
            <option v-for="status in STATUSES" :key="status" :value="status">
              {{ STATUS_NAMES[status] }}
            </option>
          </select>
        </li>
      </ul>
    </section>
  </div>
</template>