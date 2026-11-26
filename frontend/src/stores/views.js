import { reactive, watch } from 'vue'

/**
 * Saved table views ("Add view" chips), kept per browser. useTable() reads and writes them:
 *   savedViews['/transactions'] = [{ id, name, state: { q, filters, base } }]
 */
const KEY = 'metrogoose.views'
function load() {
  try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {} } catch { return {} }
}
export const savedViews = reactive(load())
watch(savedViews, () => { try { localStorage.setItem(KEY, JSON.stringify(savedViews)) } catch { /* storage unavailable */ } }, { deep: true })
