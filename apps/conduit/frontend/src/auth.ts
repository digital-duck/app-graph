import { ref, computed } from 'vue'
import type { UserResponse } from './api_client'
import { registerUser, loginUser, getCurrentUser } from './api_client'

const token = ref<string | null>(localStorage.getItem('conduit_token'))
const currentUser = ref<UserResponse | null>(null)

export function useAuth() {
  const isLoggedIn = computed(() => !!token.value)

  async function login(email: string, password: string): Promise<void> {
    const resp = await loginUser(email, password)
    token.value = resp.token
    localStorage.setItem('conduit_token', resp.token)
    currentUser.value = resp
  }

  async function register(username: string, email: string, password: string): Promise<void> {
    const resp = await registerUser(username, email, password)
    token.value = resp.token
    localStorage.setItem('conduit_token', resp.token)
    currentUser.value = resp
  }

  async function logout(): Promise<void> {
    token.value = null
    currentUser.value = null
    localStorage.removeItem('conduit_token')
  }

  async function fetchCurrentUser(): Promise<void> {
    if (!token.value) return
    try {
      currentUser.value = await getCurrentUser(token.value)
    } catch {
      token.value = null
      localStorage.removeItem('conduit_token')
    }
  }

  return { token, currentUser, isLoggedIn, login, register, logout, fetchCurrentUser }
}