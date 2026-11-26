/**
 * The period and account every money page is filtered by. One shared choice, kept for the browser session,
 * so moving from Overview to Expenses keeps the same dates.
 *   const { period, params } = usePeriod()
 *   period.range    [fromISO, toISO] or null for everything loaded
 *   period.account  'all' or an account id as a string (Segmented works with strings)
 *   params.value    { from, to, account_id } ready for api.get()
 */
import { computed, reactive, watch } from 'vue'

const KEY = 'metrogoose.period'
function saved() {
  try { const v = JSON.parse(sessionStorage.getItem(KEY) || 'null'); return v && typeof v === 'object' ? v : {} } catch { return {} }
}
const s = saved()
export const period = reactive({ range: Array.isArray(s.range) && s.range.length === 2 ? s.range : null, account: typeof s.account === 'string' ? s.account : 'all' })
watch(period, () => { try { sessionStorage.setItem(KEY, JSON.stringify(period)) } catch { /* storage unavailable */ } }, { deep: true })

export const periodParams = computed(() => ({
  from: period.range?.[0] || null,
  to: period.range?.[1] || null,
  account_id: period.account && period.account !== 'all' ? Number(period.account) : null,
}))
export const isFiltered = computed(() => !!period.range || period.account !== 'all')
export function resetPeriod() { period.range = null; period.account = 'all' }

export const usePeriod = () => ({ period, params: periodParams, isFiltered, reset: resetPeriod })
