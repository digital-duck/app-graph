<script setup lang="ts">
import type { Task } from '../tasksApi'
import TaskMeta from './TaskMeta.vue'

const props = defineProps<{ task: Task; readonly?: boolean }>()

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
      :checked="props.task.status === 'done'"
      :disabled="props.readonly"
      :aria-label="`${props.task.title} done`"
      @change="emit('toggle', props.task.id)"
    />
    <div class="task-body">
      <button type="button" class="task-open" @click="emit('open', props.task.id)">
        <span
          class="task-title"
          :class="{ completed: props.task.status === 'done' }"
        >{{ props.task.title }}</span>
      </button>
      <TaskMeta :task="props.task" />
    </div>
    <button
      v-if="!props.readonly"
      type="button"
      class="button-ghost"
      :aria-label="`Delete ${props.task.title}`"
      @click="emit('delete', props.task.id)"
    >Delete</button>
  </li>
</template>