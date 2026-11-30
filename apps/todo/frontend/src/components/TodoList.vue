<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { createTodo, deleteTodo, getTodos, toggleTodo } from '../api'
import type { Todo } from '../api'
import TodoItem from './TodoItem.vue'

const todos = ref<Todo[]>([])
const newTitle = ref<string>('')

onMounted(async () => {
  const result = await getTodos()
  todos.value = result ?? []
})

async function onSubmit() {
  const title = newTitle.value.trim()
  if (!title) return
  const created = await createTodo(title)
  todos.value = [...todos.value, created]
  newTitle.value = ''
}

async function onToggle(id: number) {
  const target = todos.value.find((t) => t.id === id)
  if (!target) return
  const completed = !target.completed
  await toggleTodo(id, completed)
  todos.value = todos.value.map((t) => (t.id === id ? { ...t, completed } : t))
}

async function onDelete(id: number) {
  await deleteTodo(id)
  todos.value = todos.value.filter((t) => t.id !== id)
}
</script>

<template>
  <section class="todo-list">
    <form class="todo-form" @submit.prevent="onSubmit">
      <input v-model="newTitle" type="text" placeholder="New todo" />
      <button type="submit">Add</button>
    </form>

    <p v-if="todos.length === 0" class="empty">No todos yet.</p>

    <ul v-else class="items">
      <TodoItem
        v-for="todo in todos"
        :key="todo.id"
        :todo="todo"
        @toggle="onToggle"
        @delete="onDelete"
      />
    </ul>
  </section>
</template>

<style scoped>
.todo-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.todo-form {
  display: flex;
  gap: 0.5rem;
}

.items {
  list-style: none;
  margin: 0;
  padding: 0;
}

.empty {
  color: #666;
}
</style>