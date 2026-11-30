<script setup lang="ts">
import { ref } from 'vue'
import { useAuth } from '../auth'

const emit = defineEmits<{ loggedIn: [] }>()

const { login, register } = useAuth()

const mode = ref<'login' | 'register'>('login')
const email = ref('')
const password = ref('')
const username = ref('')
const error = ref('')

function toggleMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  error.value = ''
}

async function handleSubmit() {
  try {
    if (mode.value === 'login') {
      await login(email.value, password.value)
    } else {
      await register(username.value, email.value, password.value)
    }
    emit('loggedIn')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Authentication failed'
  }
}
</script>

<template>
  <form @submit.prevent="handleSubmit">
    <button type="button" @click="toggleMode">
      {{ mode === 'login' ? 'Need an account? Register' : 'Have an account? Sign in' }}
    </button>

    <div v-if="mode === 'register'">
      <input v-model="username" type="text" placeholder="Username" required />
    </div>

    <div>
      <input v-model="email" type="email" placeholder="Email" required />
    </div>

    <div>
      <input v-model="password" type="password" placeholder="Password" required />
    </div>

    <p v-if="error" class="error">{{ error }}</p>

    <button type="submit">{{ mode === 'login' ? 'Sign in' : 'Register' }}</button>
  </form>
</template>

<style scoped>
.error {
  color: red;
}
</style>