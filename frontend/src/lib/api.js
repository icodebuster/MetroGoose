/**
 * The one way the app talks to the backend. Paths are relative to /api:
 *   const rows = await api.get('/transactions', { from: '2026-08-01', account_id: 1 })   // null, undefined and '' params are left out
 *   const row = await api.patch(`/transactions/${id}`, { category_id: 4 })
 *   await api.upload('/imports', formData)                                                // multipart, for PDFs
 * The session is an httpOnly cookie, so every call sends credentials.
 * Failures throw ApiError: `status` (0 when the server could not be reached), `message` (FastAPI's `detail`, readable) and `body`.
 * A 401 anywhere except the auth endpoints means the session ended: the handler set in main.js clears it and opens the sign-in page.
 */
export const API_BASE = '/api'

export class ApiError extends Error {
  constructor(status, message, body) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.body = body
  }
}

let onUnauthorized = null
/** Called once from main.js with what to do when the session has ended. */
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn }

/** FastAPI errors are { detail: string } or { detail: [{ loc, msg }] } for validation. */
function messageOf(body, status, statusText) {
  const d = body && typeof body === 'object' ? body.detail : null
  if (typeof d === 'string' && d) return d
  if (Array.isArray(d) && d.length) {
    return d.map((e) => {
      if (typeof e === 'string') return e
      const field = Array.isArray(e.loc) ? e.loc.filter((p) => p !== 'body' && p !== 'query' && p !== 'path').join('.') : ''
      return field ? `${field}: ${e.msg}` : e.msg || JSON.stringify(e)
    }).join('; ')
  }
  if (d && typeof d === 'object' && d.message) return String(d.message)
  if (typeof body === 'string' && body && body.length < 300) return body
  return `Request failed (${status}${statusText ? ' ' + statusText : ''})`
}

export function buildUrl(path, params) {
  const url = path.startsWith(API_BASE + '/') || /^https?:/.test(path) ? path : API_BASE + (path.startsWith('/') ? path : '/' + path)
  if (!params) return url
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v == null || v === '') continue
    if (Array.isArray(v)) { for (const x of v) if (x != null && x !== '') q.append(k, String(x)) }
    else q.append(k, String(v))
  }
  const s = q.toString()
  return s ? `${url}${url.includes('?') ? '&' : '?'}${s}` : url
}

async function request(method, path, { params, body, form, signal } = {}) {
  const init = { method, credentials: 'include', headers: { Accept: 'application/json' }, signal }
  if (form) init.body = form // the browser sets the multipart boundary
  else if (body !== undefined) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body) }
  let res
  try { res = await fetch(buildUrl(path, params), init) } catch (e) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError(0, 'The server could not be reached. Check that the backend is running.', null)
  }
  const text = res.status === 204 ? '' : await res.text()
  let data = null
  if (text) { try { data = JSON.parse(text) } catch { data = text } }
  if (!res.ok) {
    const err = new ApiError(res.status, messageOf(data, res.status, res.statusText), data)
    if (res.status === 401 && !/\/auth\//.test(path)) onUnauthorized?.(err)
    throw err
  }
  return data
}

export const api = {
  get: (path, params, opts) => request('GET', path, { ...opts, params }),
  post: (path, body, opts) => request('POST', path, { ...opts, body }),
  put: (path, body, opts) => request('PUT', path, { ...opts, body }),
  patch: (path, body, opts) => request('PATCH', path, { ...opts, body }),
  del: (path, params, opts) => request('DELETE', path, { ...opts, params }),
  upload: (path, form, opts) => request('POST', path, { ...opts, form }),
}
