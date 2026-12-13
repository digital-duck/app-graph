<script setup lang="ts">
import { ref, watch } from 'vue';
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router';
import { fetchCurrentUser } from './authApi';
import type { User } from './authApi';
import { endSession, sessionToken } from './session';

const route = useRoute();
const router = useRouter();
const currentUser = ref<User | null>(null);

async function loadUser(): Promise<void> {
  if (!sessionToken.value) {
    currentUser.value = null;
    return;
  }
  try {
    currentUser.value = await fetchCurrentUser();
  } catch {
    // errors are intentionally ignored
  }
}

watch(
  sessionToken,
  (token) => {
    void loadUser();
    if (!token && !route.meta.public) {
      void router.push({ name: 'login', query: { redirect: route.fullPath } });
    }
  },
  { immediate: true },
);
</script>

<template>
  <div class="app-root">
    <header v-if="sessionToken" class="app-topbar">
      <RouterLink to="/projects" class="app-brand" aria-label="Home: projects">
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
          <path d="M7 10l1.5 1.5L11 8.5" />
          <path d="M14 10h10" />
          <path d="M7 16l1.5 1.5L11 14.5" />
          <path d="M14 16h10" />
          <circle class="app-logo-person" cx="11" cy="22" r="2.5" />
          <path class="app-logo-person" d="M6.5 28c0-2.5 2-4 4.5-4s4.5 1.5 4.5 4" />
        </svg>
        <span class="app-brand-name">Todo</span>
      </RouterLink>
      <div class="app-topbar-end">
        <nav v-if="currentUser?.is_admin" class="app-admin-nav" aria-label="Admin">
          <RouterLink to="/users">Users</RouterLink>
          <RouterLink to="/data">Data</RouterLink>
        </nav>
        <span class="app-user">{{ currentUser?.email }}</span>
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