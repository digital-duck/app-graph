<script setup lang="ts">
import { ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { fetchCurrentUser } from './authApi'
import type { User } from './authApi'
import { endSession, sessionToken } from './session'

const route = useRoute()
const router = useRouter()
const user = ref<User | null>(null)

watch(
  sessionToken,
  async (token) => {
    user.value = null
    if (!token) return
    try {
      const me = await fetchCurrentUser()
      if (sessionToken.value === token) user.value = me
    } catch {
      // an expired token has already ended the session; otherwise the page reports its own errors
    }
  },
  { immediate: true },
)

// signed out, by the button or by a 401: leave the protected page
watch(sessionToken, (token) => {
  if (!token && !route.meta.public) void router.push({ name: 'login', query: { redirect: route.fullPath } })
})
</script>

<template>
  <div class="app-root">
    <header v-if="sessionToken" class="app-topbar">
      <RouterLink class="app-brand" to="/projects" aria-label="Home: projects">
        <svg class="app-logo" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="3" y="3" width="20" height="25" rx="3" />
          <path d="M7 11l1.5 1.5L11.5 9.5M14.5 11H19" />
          <path d="M7 19l1.5 1.5L11.5 17.5M14.5 19H17" />
          <circle class="app-logo-person" cx="24" cy="17" r="3.5" />
          <path class="app-logo-person" d="M17.5 29c.7-3.3 3.2-5.2 6.5-5.2s5.8 1.9 6.5 5.2z" />
        </svg>
        <span class="app-brand-name">Todo</span>
      </RouterLink>
      <div class="app-topbar-end">
        <nav v-if="user?.is_admin" class="app-admin-nav" aria-label="Admin">
          <RouterLink to="/users">Users</RouterLink>
          <RouterLink to="/data">Data</RouterLink>
        </nav>
        <span class="app-user">{{ user?.email }}</span>
        <button type="button" class="app-signout" @click="endSession">Sign out</button>
      </div>
    </header>
    <div :class="{ 'app-shell': sessionToken }">
      <aside v-if="sessionToken" class="app-sidebar">
        <nav class="app-nav" aria-label="Main">
          <RouterLink to="/projects">Projects</RouterLink>
          <RouterLink to="/tasks">Tasks</RouterLink>
          <RouterLink to="/notes">Notes</RouterLink>
          <RouterLink to="/contacts">Contacts</RouterLink>
        </nav>
      </aside>
      <div class="app-content">
        <RouterView />
      </div>
    </div>
  </div>
</template>
