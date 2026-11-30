<script setup lang="ts">
import { onMounted } from 'vue'
import { useAuth } from './auth'
import LoginForm from './components/LoginForm.vue'
import ItemDashboard from './components/ItemDashboard.vue'

const { isLoggedIn, fetchCurrentUser } = useAuth()

function handleLoggedIn(): void {}

onMounted(async () => {
  if (isLoggedIn.value) await fetchCurrentUser()
})
</script>

<template>
  <LoginForm v-if="!isLoggedIn" @loggedIn="handleLoggedIn" />
  <ItemDashboard v-else />
</template>

<style scoped>
</style>