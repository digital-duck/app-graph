<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { fetchCurrentUser } from './authApi'
import type { User } from './authApi'
import { endSession, sessionToken } from './session'

const route = useRoute()
const router = useRouter()

const user = ref<User | null>(null)
const isAdmin = computed<boolean>(() => user.value?.is_admin === true)

async function loadUser(): Promise<void> {
  if (!sessionToken.value) {
    user.value = null
    return
  }
  try {
    user.value = await fetchCurrentUser()
  } catch {
    // errors are intentionally ignored
  }
}

onMounted(loadUser)

watch(sessionToken, (token) => {
  void loadUser()
  if (token === null && !route.meta.public) {
    void router.push({ name: 'login', query: { redirect: route.fullPath } })
  }
})
</script>

<template>
  <div class="app-root">
    <header v-if="sessionToken" class="app-topbar">
      <RouterLink class="app-brand" to="/projects" aria-label="Home: projects">
        <svg
          class="app-logo"
          viewBox="0 0 32 32"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <rect x="3" y="3" width="26" height="26" rx="4" />
          <path d="M8 10h6M8 15h6M8 20h6" />
          <circle class="app-logo-person" cx="22" cy="12" r="3" />
          <path class="app-logo-person" d="M16.5 24c0-3 2.5-5 5.5-5s5.5 2 5.5 5" />
        </svg>
        <span class="app-brand-name">Todo</span>
      </RouterLink>
      <div class="app-topbar-end">
        <nav v-if="isAdmin" class="app-admin-nav" aria-label="Admin">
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
          <RouterLink to="/projects">
            <span class="app-nav-icon" aria-hidden="true">📁</span>
            <span class="app-nav-label">Projects</span>
          </RouterLink>
          <RouterLink to="/tasks">
            <span class="app-nav-icon" aria-hidden="true">✅</span>
            <span class="app-nav-label">Tasks</span>
          </RouterLink>
          <RouterLink to="/notes">
            <span class="app-nav-icon" aria-hidden="true">📝</span>
            <span class="app-nav-label">Notes</span>
          </RouterLink>
          <RouterLink to="/contacts">
            <span class="app-nav-icon" aria-hidden="true">👤</span>
            <span class="app-nav-label">Contacts</span>
          </RouterLink>
        </nav>
      </aside>
      <div class="app-content">
        <RouterView />
      </div>
    </div>
  </div>
</template>