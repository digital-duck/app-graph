<script setup lang="ts">
import { onMounted } from 'vue'
import { useAuth } from './auth'
import LoginForm from './components/LoginForm.vue'
import ConduitApp from './components/ConduitApp.vue'

const auth = useAuth()

onMounted(() => auth.fetchCurrentUser())
</script>

<template>
  <LoginForm v-if="!auth.isLoggedIn.value" @loggedIn="() => {}" />
  <ConduitApp v-else />
</template>

<style scoped>
</style>