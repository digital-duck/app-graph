import { ref, computed } from 'vue'
import { loginForToken, getMe, getSummary } from './api'
import type { UserPublic, Summary } from './api'

const token = ref<string | null>(localStorage.getItem('access_token'))
const currentUser = ref<UserPublic | null>(null)
const summary = ref<Summary | null>(null)

export function useAuth() {
  const isLoggedIn = computed(() => !!token.value)

  async function login(email: string, password: string): Promise<void> {
    const result = await loginForToken(email, password)
    token.value = result.access_token
    localStorage.setItem('access_token', result.access_token)
    await fetchCurrentUser()
  }

  function logout(): void {
    token.value = null
    currentUser.value = null
    summary.value = null
    localStorage.removeItem('access_token')
  }

  async function fetchCurrentUser(): Promise<void> {
    if (token.value) {
      currentUser.value = await getMe(token.value)
      summary.value = await getSummary(token.value)
    }
  }

  return { isLoggedIn, token, currentUser, summary, login, logout, fetchCurrentUser }
}