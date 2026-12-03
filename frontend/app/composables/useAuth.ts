import type { User } from '#shared/types/auth'

/**
 * The logged-in player. The session is an HttpOnly cookie set by FastAPI, so the page never sees a token;
 * it just asks /api/me who is logged in.
 */
export function useAuth() {
  const user = useState<User | null>('user', () => null)
  const loaded = useState('user-loaded', () => false)
  const loggedIn = computed(() => !!user.value)

  async function refresh() {
    try {
      user.value = (await $fetch<{ user: User }>('/api/me')).user
    }
    catch {
      user.value = null
    }
    loaded.value = true
  }

  async function ensure() {
    if (!loaded.value) await refresh()
  }

  async function login(email: string, password: string) {
    user.value = (await $fetch<{ user: User }>('/api/auth/login', { method: 'POST', body: { email, password } })).user
  }

  async function register(input: { email: string, password: string, username: string, inGameId?: string }) {
    user.value = (await $fetch<{ user: User }>('/api/auth/register', { method: 'POST', body: input })).user
  }

  async function logout() {
    try { await $fetch('/api/auth/logout', { method: 'POST' }) }
    catch {}
    user.value = null
    useState('game').value = null
    await navigateTo('/login')
  }

  function forgotPassword(email: string) {
    return $fetch<{ ok: true, message: string }>('/api/auth/forgot', { method: 'POST', body: { email } })
  }

  function resetPassword(token: string, password: string) {
    return $fetch('/api/auth/reset', { method: 'POST', body: { token, password } })
  }

  async function updateUsername(username: string) {
    user.value = (await $fetch<{ user: User }>('/api/me/username', { method: 'POST', body: { username } })).user
  }

  function changePassword(currentPassword: string, newPassword: string) {
    return $fetch('/api/me/password', { method: 'POST', body: { currentPassword, newPassword } })
  }

  return { user, loggedIn, ensure, refresh, login, register, logout, forgotPassword, resetPassword, updateUsername, changePassword }
}
