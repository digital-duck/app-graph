<script setup lang="ts">
import { ref } from 'vue'
import { STATUS_NAMES, STATUSES } from '../tasksApi'
import type { Task, TaskStatus } from '../tasksApi'
import TaskMeta from './TaskMeta.vue'

const props = defineProps<{
  tasks: Task[]
  readonly?: boolean
}>()

const emit = defineEmits<{
  move: [id: number, status: TaskStatus]
  open: [id: number]
}>()

const dragged = ref<number | null>(null)

// high priority first, then the order they were created in
const column = (status: TaskStatus) =>
  props.tasks.filter((t) => t.status === status).sort((a, b) => a.priority - b.priority || a.id - b.id)

function move(id: number, status: TaskStatus) {
  const task = props.tasks.find((t) => t.id === id)
  if (task && task.status !== status && !props.readonly) emit('move', id, status)
}

// Firefox starts a drag only if it carries data
function onDragStart(id: number, event: DragEvent) {
  dragged.value = id
  event.dataTransfer?.setData('text/plain', String(id))
}

function onDrop(status: TaskStatus) {
  if (dragged.value !== null) move(dragged.value, status)
  dragged.value = null
}
</script>

<template>
  <div class="board">
    <section
      v-for="status in STATUSES"
      :key="status"
      class="board-column"
      :data-status="status"
      :aria-label="STATUS_NAMES[status]"
      @dragover.prevent
      @drop.prevent="onDrop(status)"
    >
      <h3 class="board-heading">{{ STATUS_NAMES[status] }} <span class="board-count">{{ column(status).length }}</span></h3>
      <ul class="board-cards">
        <li
          v-for="task in column(status)"
          :key="task.id"
          class="card"
          :draggable="!readonly"
          @dragstart="onDragStart(task.id, $event)"
          @dragend="dragged = null"
        >
          <button type="button" class="task-open" @click="emit('open', task.id)">
            <span class="task-title">{{ task.title }}</span>
          </button>
          <TaskMeta :task="task" />
          <select
            v-if="!readonly"
            class="card-status"
            :value="task.status"
            :aria-label="`Status of ${task.title}`"
            @change="move(task.id, ($event.target as HTMLSelectElement).value as TaskStatus)"
          >
            <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
          </select>
        </li>
      </ul>
    </section>
  </div>
</template>
