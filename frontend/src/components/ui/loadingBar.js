/**
 * Driver for <LoadingBar />, the thin bar across the top of the window while a page or a request loads.
 *   import { start, set, done, fail } from '@/components/ui/loadingBar'
 *   start()     work began. Calls are counted: three starts need three dones before the bar finishes.
 *   set(0.6)    known progress, 0 to 1. Without it the bar trickles forward on its own and never reaches the end.
 *   done()      one piece of work finished. The bar fills and fades when the last one is done.
 *   fail()      the work failed: the bar turns red and fades, and the count is cleared.
 * Mount one <LoadingBar /> (in App.vue) to show it. Nothing here touches the DOM, so calling these with no bar mounted is harmless.
 * createLoadingBar() makes a separate driver for a bar of its own (a panel, a card):
 *   const bar = createLoadingBar()      <LoadingBar inline :source="bar" />      bar.start()
 */
import { reactive } from 'vue'

/** The bar creeps towards this fraction while it waits and only passes it on done(). */
const CAP = 0.94

export function createLoadingBar() {
  /** status: idle | loading | done | error. value: 0 to 1. pending: starts that have not finished yet. */
  const state = reactive({ status: 'idle', value: 0, pending: 0 })
  let timer = null
  const stop = () => { clearInterval(timer); timer = null }
  // Each step covers a random slice of what is left, so the bar slows down as it nears the end.
  const trickle = () => { if (state.value < CAP) state.value = Math.min(CAP, state.value + (CAP - state.value) * (0.04 + Math.random() * 0.1)) }

  function start() {
    state.pending++
    if (state.status === 'loading') return
    state.status = 'loading'
    state.value = 0.08
    stop()
    timer = setInterval(trickle, 280)
  }
  function set(fraction) {
    if (state.status !== 'loading') start()
    state.value = Math.max(0, Math.min(0.995, Number(fraction) || 0))
  }
  function done() {
    if (state.status !== 'loading') return
    state.pending = Math.max(0, state.pending - 1)
    if (state.pending) return
    stop()
    state.status = 'done'
    state.value = 1
  }
  function fail() {
    if (state.status !== 'loading') return
    stop()
    state.pending = 0
    state.status = 'error'
  }
  return { state, start, set, done, fail }
}

/** The app-wide driver: the one a plain <LoadingBar /> listens to. */
export const loadingBar = createLoadingBar()
export const { start, set, done, fail } = loadingBar
