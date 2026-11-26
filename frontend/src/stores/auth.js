import { reactive } from 'vue'
import { api } from '@/lib/api'

/**
 * Who is signed in. The session itself is an httpOnly cookie set by the backend; this only mirrors it.
 *   auth.user   { id, email, display_name, member_id } or null
 *   auth.ready  true once the first check has finished (the router waits for it)
 *   auth.error  set when the server could not be reached, so the sign-in page can say so
 */
export const auth = reactive({ user: null, ready: false, error: '' })

let pending = null
/** Ask the backend who we are. Runs once; pass force to ask again. */
export function load(force = false) {
  if (pending && !force) return pending
  pending = api.get('/auth/me')
    .then((u) => { auth.user = u; auth.error = '' })
    .catch((e) => { auth.user = null; auth.error = e.status === 401 ? '' : e.message })
    .finally(() => { auth.ready = true })
  return pending
}

export async function login(email, password) {
  const u = await api.post('/auth/login', { email, password })
  auth.user = u
  auth.error = ''
  auth.ready = true
  return u
}

export async function logout() {
  try { await api.post('/auth/logout') } catch { /* the cookie may already be gone */ }
  clearSession()
}

/** Forget the user locally (the session ended, or sign-out). */
export function clearSession() { auth.user = null }

export const useAuth = () => ({ auth, load, login, logout, clearSession })
