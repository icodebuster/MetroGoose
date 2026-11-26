/**
 * Option lists and coverage used across the app, loaded once from GET /api/meta:
 *   const { meta, load, categoryOptions, accountOptions } = useMeta()
 *   meta.categories [{ id, key, name, kind, default_nature, tone, description }] (key is set on built-in categories), meta.accounts [{ id, member, balance, covered_to, behind }],
 *   meta.merchants [{ id, name }], meta.coverage { min_date, max_date, average_from }, meta.ai { enabled, model }
 * Call reload() after anything that changes them (a new category, an import).
 */
import { reactive } from 'vue'
import { api } from '@/lib/api'

export const meta = reactive({ ready: false, error: null, categories: [], accounts: [], merchants: [], coverage: {}, natures: [], frequencies: [], ai: { enabled: false } })
let pending = null

export function loadMeta(force = false) {
  if (meta.ready && !force) return Promise.resolve(meta)
  if (!pending || force) {
    pending = api.get('/meta').then((d) => { Object.assign(meta, d, { ready: true, error: null }); return meta })
      .catch((e) => { meta.error = e; throw e }).finally(() => { pending = null })
  }
  return pending
}
export const reloadMeta = () => loadMeta(true)

/** Options for a category picker. kinds: which sides of the ledger to offer, e.g. ['expense']. */
export const categoryOptions = (kinds) => meta.categories.filter((c) => !kinds || kinds.includes(c.kind)).map((c) => ({ label: c.name, value: c.id, sub: c.description || undefined }))
export const categoryById = (id) => meta.categories.find((c) => c.id === id)
/** A built-in category by its key ('groceries', 'savings_in', 'uncategorised'). The household may have renamed it. */
export const categoryByKey = (key) => meta.categories.find((c) => c.key === key)
/** What the household calls a built-in category, with a plain fallback until the list has loaded. */
export const categoryName = (key, fallback) => categoryByKey(key)?.name || fallback
export const categoryTone = (name) => meta.categories.find((c) => c.name === name)?.tone || 'gray'
export const accountOptions = () => meta.accounts.map((a) => ({ label: `${a.member} (..${a.number_last4})`, value: a.id }))

export const useMeta = () => ({ meta, load: loadMeta, reload: reloadMeta, categoryOptions, categoryById, categoryTone, accountOptions })
