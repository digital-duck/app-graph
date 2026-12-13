<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { login, register, registrationStatus } from '../authApi'
import { ApiError } from '../http'
import { startSession } from '../session'

const route = useRoute()
const router = useRouter()

const email = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
const registrationOpen = ref(false)
const registerMode = ref(false)

const title = computed(() => (registerMode.value ? 'Create account' : 'Sign in'))
const canSubmit = computed(() => !busy.value && email.value !== '' && password.value !== '')

function messageFor(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 401) return 'Wrong email or password.'
    if (err.status === 403) return 'Registration is closed. Ask an admin for an account.'
    if (err.status === 409) return 'That email is already registered.'
    if (err.status === 422) return 'Enter a valid email address and a password of the required length.'
  }
  return 'Could not reach the server.'
}

function redirectTarget(): string {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
    return redirect
  }
  return '/projects'
}

function toggleMode() {
  registerMode.value = !registerMode.value
  error.value = ''
}

async function submit() {
  if (!canSubmit.value) return
  busy.value = true
  error.value = ''
  try {
    if (registerMode.value) {
      await register(email.value, password.value)
    }
    const token = await login(email.value, password.value)
    startSession(token.access_token)
    await router.replace(redirectTarget())
  } catch (err) {
    error.value = messageFor(err)
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  try {
    const status = await registrationStatus()
    registrationOpen.value = status.open
    registerMode.value = status.open
  } catch {
    registrationOpen.value = false
    registerMode.value = false
  }
})
</script>

<template>
  <main class="auth-app">
    <h1>{{ title }}</h1>
    <form class="auth-form" @submit.prevent="submit">
      <p v-if="registerMode" class="auth-note">
        This first account becomes the administrator.
      </p>
      <label for="auth-email">Email</label>
      <input id="auth-email" v-model="email" type="email" autocomplete="email" />
      <label for="auth-password">Password</label>
      <input
        id="auth-password"
        v-model="password"
        type="password"
        :autocomplete="registerMode ? 'new-password' : 'current-password'"
      />
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
      <button type="submit" class="button-primary" :disabled="!canSubmit">{{ title }}</button>
      <button v-if="registrationOpen" type="button" class="auth-switch" @click="toggleMode">
        {{ registerMode ? 'Sign in instead' : 'Create account instead' }}
      </button>
    </form>
  </main>
</template>