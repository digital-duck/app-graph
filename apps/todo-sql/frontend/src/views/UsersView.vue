<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { listUsers, register } from '../authApi'
import type { User } from '../authApi'
import { ApiError } from '../http'

const users = ref<User[]>([])
const email = ref<string>('')
const password = ref<string>('')
const error = ref<string>('')

const MESSAGES: Record<number, string> = {
  403: 'Only an admin can manage accounts.',
  409: 'That email is already registered.',
  422: 'Enter a valid email and a password of 8 to 72 characters.',
}

async function attempt(action: () => Promise<void>) {
  try {
    await action()
    error.value = ''
  } catch (failure) {
    error.value = MESSAGES[failure instanceof ApiError ? failure.status : 0] ?? 'Could not reach the server.'
  }
}

onMounted(() =>
  attempt(async () => {
    users.value = await listUsers()
  }),
)

async function onAdd() {
  await attempt(async () => {
    const created = await register(email.value, password.value)
    users.value = [...users.value, created]
    email.value = ''
    password.value = ''
  })
}
</script>

<template>
  <main class="page">
    <section class="panel">
      <h1>Users</h1>
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <ul class="rows">
        <li v-for="user in users" :key="user.id" class="row">
          <span class="row-main">{{ user.email }}</span>
          <span v-if="user.is_admin" class="badge badge-active">admin</span>
        </li>
      </ul>
    </section>
    <section class="panel">
      <h2>Add an account</h2>
      <form class="field-form" @submit.prevent="onAdd">
        <label class="field">
          Email
          <input v-model="email" type="email" autocomplete="off" required />
        </label>
        <label class="field">
          Initial password
          <input v-model="password" type="password" autocomplete="new-password" minlength="8" required />
        </label>
        <div class="actions field-wide">
          <button type="submit" class="button-primary" :disabled="!email || !password">Add account</button>
        </div>
      </form>
    </section>
  </main>
</template>
