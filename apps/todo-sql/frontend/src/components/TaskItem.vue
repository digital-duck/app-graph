<script setup lang="ts">
import type { Task } from '../tasksApi'
import TaskMeta from './TaskMeta.vue'

defineProps<{ task: Task; readonly?: boolean }>()

const emit = defineEmits<{
  toggle: [id: number]
  open: [id: number]
  delete: [id: number]
}>()
</script>

<template>
  <li class="task-item">
    <input
      type="checkbox"
      :checked="task.status === 'done'"
      :aria-label="`${task.title} done`"
      :disabled="readonly"
      @change="emit('toggle', task.id)"
    />
    <div class="task-body">
      <button type="button" class="task-open" @click="emit('open', task.id)">
        <span class="task-title" :class="{ completed: task.status === 'done' }">{{
          task.title
        }}</span>
      </button>
      <TaskMeta :task="task" />
    </div>
    <button
      v-if="!readonly"
      type="button"
      class="button-ghost"
      :aria-label="`Delete ${task.title}`"
      @click="emit('delete', task.id)"
    >
      Delete
    </button>
  </li>
</template>