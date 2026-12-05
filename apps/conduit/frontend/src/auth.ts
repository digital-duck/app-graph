import { ref, computed } from 'vue'
import type { UserResponse } from './api'
import { registerUser, loginUser, getCurrentUser } from './api'

const token = ref<string | null>(localStorage.getItem('conduit_token'))
const currentUser = ref<UserResponse | null>(null)

export function useAuth() {
  const isLoggedIn = computed(() => !!token.value)

  function startSession(user: UserResponse): void {
    token.value = user.token
    localStorage.setItem('conduit_token', user.token)
    currentUser.value = user
  }

  async function login(email: string, password: string): Promise<void> {
    startSession(await loginUser(email, password))
  }

  async function register(username: string, email: string, password: string): Promise<void> {
    startSession(await registerUser(username, email, password))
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