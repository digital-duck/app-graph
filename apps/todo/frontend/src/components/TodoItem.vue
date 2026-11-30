<script setup lang="ts">
import type { Todo } from '../api'

const props = defineProps<{
  todo: Todo
}>()

const emit = defineEmits<{
  toggle: [id: number]
  delete: [id: number]
}>()

function onToggle() {
  emit('toggle', props.todo.id)
}

function onDelete() {
  emit('delete', props.todo.id)
}
</script>

<template>
  <li class="todo-item">
    <input type="checkbox" :checked="todo.completed" @change="onToggle" />
    <span :class="{ completed: todo.completed }">{{ todo.title }}</span>
    <button type="button" @click="onDelete">Delete</button>
  </li>
</template>

<style scoped>
.todo-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.completed {
  text-decoration: line-through;
}
</style>