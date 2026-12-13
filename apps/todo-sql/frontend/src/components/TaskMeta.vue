<script setup lang="ts">
import { computed } from 'vue'
import { isOverdue } from '../dates'
import { PRIORITY_NAMES, type Task } from '../tasksApi'

const props = defineProps<{ task: Task }>()

const overdue = computed(() => isOverdue(props.task))
const priorityName = computed(
  () => PRIORITY_NAMES[props.task.priority] ?? String(props.task.priority),
)
</script>

<template>
  <span class="task-meta">
    <span v-if="task.blocked" class="badge badge-blocked">Blocked</span>
    <span
      v-if="task.priority !== 2"
      class="badge"
      :class="{ 'badge-high': task.priority === 1 }"
    >{{ priorityName }}</span>
    <span v-if="task.status === 'in_progress'" class="badge badge-active">In progress</span>
    <span v-if="task.due_date" class="task-due" :class="{ overdue }">{{ overdue ? 'Overdue' : 'Due' }} {{ task.due_date }}</span>
    <span v-for="tag in task.tags" :key="tag" class="badge tag">{{ tag }}</span>
    <span v-if="task.assignee_email" class="task-assignee">{{ task.assignee_email }}</span>
  </span>
</template>