/**
 * Shared by Combobox, PeoplePicker and AddressInput: an option list anchored under a text field.
 *   useLookup(getSearch, getDelay)  debounced async search where only the latest answer counts
 *   useListNav(count, listEl)       the highlighted row of a listbox: Up / Down / Home / End
 *   reflow()                        ask open popovers to re-clamp after their content changed height
 */
import { nextTick, onBeforeUnmount, ref } from 'vue'

/**
 * getSearch: () => async (query) => array. getDelay: () => ms to wait after the last key press.
 * state: idle | loading | done | failed. run(q) clears the results and waits; run(q, true) asks at once.
 * Every run gets a number, and an answer is used only while its number is still the latest one,
 * so a slow reply to "ve" can never replace the reply to "velocity".
 */
export function useLookup(getSearch, getDelay = () => 250) {
  const results = ref([])
  const state = ref('idle')
  let seq = 0, timer = 0, last = ''
  function stop() { seq++; clearTimeout(timer) }
  function reset() { stop(); results.value = []; state.value = 'idle' }
  function run(q, now = false) {
    stop()
    const id = seq
    last = q
    results.value = []
    state.value = 'loading'
    timer = setTimeout(async () => {
      try {
        const r = await getSearch()(q)
        if (id !== seq) return
        results.value = Array.isArray(r) ? r : []
        state.value = 'done'
      } catch {
        if (id === seq) state.value = 'failed'
      }
    }, now ? 0 : getDelay())
  }
  const retry = () => run(last, true)
  onBeforeUnmount(stop)
  return { results, state, run, retry, reset }
}

/** count: () => number of rows. listEl: ref of the scroll area; the highlighted row carries data-hi="true". */
export function useListNav(count, listEl) {
  const hi = ref(0)
  const scroll = () => nextTick(() => listEl.value?.querySelector('[data-hi="true"]')?.scrollIntoView({ block: 'nearest' }))
  function move(to) {
    const n = count()
    if (!n) return
    hi.value = ((to % n) + n) % n
    scroll()
  }
  /** Returns true when the key moved the highlight. Home and End with a modifier are left to the text field. */
  function key(e) {
    const n = count()
    if (!n || e.altKey || e.ctrlKey || e.metaKey) return false
    if (e.key === 'ArrowDown') move(hi.value + 1)
    else if (e.key === 'ArrowUp') move(hi.value - 1)
    else if (e.key === 'Home' && !e.shiftKey) move(0)
    else if (e.key === 'End' && !e.shiftKey) move(n - 1)
    else return false
    e.preventDefault()
    return true
  }
  return { hi, move, key, scroll }
}

/** usePopover re-clamps its panel on a window resize; fire one after the list grew or shrank so it still fits the screen. */
export const reflow = () => nextTick(() => window.dispatchEvent(new Event('resize')))
