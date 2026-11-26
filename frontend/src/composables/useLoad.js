/**
 * Load something from the API and keep its loading and error state.
 *   const { data, status, error, reload } = useLoad(() => api.get('/expenses', params.value), { watch: params })
 * status: 'loading' (nothing to show yet) | 'ready' | 'error'. While a reload runs, data keeps the last answer and
 * `refreshing` is true, so the page does not blank out. A slow answer to an old request never replaces a newer one.
 * watch: a ref, getter or array of them; the loader runs again when they change.
 */
import { onMounted, ref, shallowRef, watch as vueWatch } from 'vue'

export function useLoad(loader, { watch, immediate = true } = {}) {
  const data = shallowRef(null)
  const status = ref('loading')
  const error = ref(null)
  const refreshing = ref(false)
  let seq = 0
  async function reload() {
    const n = ++seq
    refreshing.value = true
    if (data.value == null) status.value = 'loading'
    try {
      const d = await loader()
      if (n !== seq) return
      data.value = d
      status.value = 'ready'
      error.value = null
    } catch (e) {
      if (n !== seq) return
      error.value = e
      if (data.value == null) status.value = 'error'
    } finally {
      if (n === seq) refreshing.value = false
    }
  }
  if (watch) vueWatch(watch, reload, { deep: true })
  if (immediate) onMounted(reload)
  return { data, status, error, refreshing, reload }
}
