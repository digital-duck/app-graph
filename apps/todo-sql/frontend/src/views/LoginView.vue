<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { login, register, registrationStatus } from '../authApi'
import { ApiError } from '../http'
import { startSession } from '../session'

const route = useRoute()
const router = useRouter()

// only the very first account can be created here
const open = ref<boolean>(false)
const registering = ref<boolean>(false)
const email = ref<string>('')
const password = ref<string>('')
const busy = ref<boolean>(false)
const error = ref<string>('')

const action = computed(() => (registering.value ? 'Create account' : 'Sign in'))

const MESSAGES: Record<number, string> = {
  401: 'Wrong email or password.',
  403: 'Registration is closed. Ask an admin for an account.',
  409: 'That email is already registered.',
  422: 'Enter a valid email and a password of 8 to 72 characters.',
}

function destination(): string {
  const target = route.query.redirect
  // paths inside this app only
  return typeof target === 'string' && target.startsWith('/') && !target.startsWith('//') ? target : '/projects'
}

onMounted(async () => {
  try {
    open.value = (await registrationStatus()).open
    registering.value = open.value
  } catch {
    // signing in will report that the server cannot be reached
  }
})

function switchMode() {
  registering.value = !registering.value
  error.value = ''
}

async function onSubmit() {
  busy.value = true
  error.value = ''
  try {
    if (registering.value) await register(email.value, password.value)
    const token = await login(email.value, password.value)
    startSession(token.access_token)
    await router.replace(destination())
  } catch (failure) {
    const status = failure instanceof ApiError ? failure.status : 0
    error.value = MESSAGES[status] ?? 'Could not reach the server.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="auth-app">
    <h1>{{ action }}</h1>
    <p v-if="registering" class="auth-note">This first account becomes the administrator.</p>

    <form class="auth-form" @submit.prevent="onSubmit">
      <label for="email">Email</label>
      <input id="email" v-model="email" type="email" autocomplete="username" required />

      <label for="password">Password</label>
      <input
        id="password"
        v-model="password"
        type="password"
        :autocomplete="registering ? 'new-password' : 'current-password'"
        :minlength="registering ? 8 : undefined"
        required
      />

      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>

      <button type="submit" class="button-primary" :disabled="busy || !email || !password">{{ action }}</button>
    </form>

    <button v-if="open" type="button" class="auth-switch" @click="switchMode">
      {{ registering ? 'I already have an account' : 'Create an account' }}
    </button>
  </main>
</template>
