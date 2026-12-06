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
  <div :class="{ 'app-shell': sessionToken }">
    <aside v-if="sessionToken" class="app-sidebar">
      <nav class="app-nav" aria-label="Main">
        <RouterLink to="/projects">Projects</RouterLink>
        <RouterLink to="/tasks">Tasks</RouterLink>
        <RouterLink to="/search">Search</RouterLink>
        <RouterLink to="/notes">Notes</RouterLink>
        <RouterLink to="/contacts">Contacts</RouterLink>
        <RouterLink to="/reports">Reports</RouterLink>
        <template v-if="user?.is_admin">
          <span class="app-nav-heading">Admin</span>
          <RouterLink to="/users">Users</RouterLink>
          <RouterLink to="/data">Data</RouterLink>
        </template>
      </nav>
      <div class="app-account">
        <span class="app-user">{{ user?.email }}</span>
        <button type="button" class="app-signout" @click="endSession">Sign out</button>
      </div>
    </aside>
    <div class="app-content">
      <RouterView />
    </div>
  </div>
</template>
