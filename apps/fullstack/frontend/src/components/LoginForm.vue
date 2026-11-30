<script setup lang="ts">
import { ref } from 'vue'
import { useAuth } from '../auth'

const emit = defineEmits<{ loggedIn: [] }>()

const { login } = useAuth()

const email = ref<string>('')
const password = ref<string>('')
const error = ref<string>('')
const loading = ref<boolean>(false)

async function handleSubmit(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    await login(email.value, password.value)
    emit('loggedIn')
  } catch {
    error.value = 'Invalid email or password'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <form @submit.prevent="handleSubmit">
    <input v-model="email" type="email" placeholder="Email" required />
    <input v-model="password" type="password" placeholder="Password" required />
    <p v-if="error">{{ error }}</p>
    <button type="submit" :disabled="loading">Login</button>
    <p>Don't have an account? <a href="#">Sign up</a></p>
  </form>
</template>

<style scoped>
form {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
</style>