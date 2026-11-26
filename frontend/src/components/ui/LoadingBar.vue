<script setup>
/**
 * The thin bar across the top of the window while a page or a request loads. Mount it once, in App.vue:
 * <LoadingBar />
 * It listens to the helper beside it: import { start, set, done, fail } from '@/components/ui/loadingBar'
 * start() shows it, and it trickles forward by itself. set(0.6) moves it to a known fraction.
 * done() fills it and fades it out. fail() turns it red, then fades. Starts are counted, so the bar
 * finishes when the last one is done.
 * delay: ms to wait before showing (default 150). Work that finishes sooner never shows the bar, so fast
 * pages do not flash. A failure always shows.
 * inline: sits at the top of the nearest positioned ancestor instead of the window (give the card
 * class="relative overflow-hidden") and takes its state from props: active (default true), value from 0 to 1
 * (leave it out for an indeterminate bar) and error. It finishes when active turns false or value reaches 1.
 * <LoadingBar inline :active="saving" />     <LoadingBar inline :value="sent / total" />
 * source: a driver from createLoadingBar(), for a bar with its own start() and done(). It works with inline too.
 * label: the name screen readers hear (default "Loading").
 * With reduced motion it is a static full-width bar while loading, with no trickle, slide or fade.
 */
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { loadingBar } from './loadingBar'
const props = defineProps({
  delay: { type: Number, default: 150 },
  inline: Boolean,
  active: { type: Boolean, default: true },
  value: Number,
  error: Boolean,
  source: Object,
  label: { type: String, default: 'Loading' },
})

// Either a driver (the shared helper, or `source`) or, for an inline bar without one, the props.
const driver = computed(() => props.source || (props.inline ? null : loadingBar))
const status = computed(() => {
  if (driver.value) return driver.value.state.status
  if (props.error) return 'error'
  return props.active && !(props.value >= 1) ? 'loading' : 'done'
})
const fraction = computed(() => (driver.value ? driver.value.state.value : props.value ?? null))
const indeterminate = computed(() => fraction.value == null)

const shown = ref(false), full = ref(false), failed = ref(false), fading = ref(false)
const run = ref(0) // re-keys the fill, so a new load starts from the left instead of sliding back from 100%
let showT = null, endT = null
function reset() { clearTimeout(endT); endT = null; shown.value = full.value = failed.value = fading.value = false }
/** Fill to the end, hold, fade, go. */
function finish(hold) {
  full.value = true
  clearTimeout(endT)
  endT = setTimeout(() => { fading.value = true; endT = setTimeout(reset, 320) }, hold)
}
function begin() {
  clearTimeout(showT); showT = null
  clearTimeout(endT); endT = null
  if (shown.value) run.value++ // a new load began while the last bar was still finishing
  full.value = failed.value = fading.value = false
  shown.value = true
}
watch(status, (s, was) => {
  if (s === 'loading') {
    if (shown.value) begin()
    else if (!showT) showT = setTimeout(begin, Math.max(0, props.delay))
    return
  }
  clearTimeout(showT); showT = null
  if (s === 'done') { if (shown.value && !full.value) finish(250) }
  else if (s === 'error') { if (was === 'loading') { shown.value = true; failed.value = true; fading.value = false; finish(900) } }
  else reset()
}, { immediate: true })

const width = computed(() => (full.value ? '100%' : indeterminate.value ? '32%' : `${Math.round(Math.max(0, Math.min(1, fraction.value)) * 1000) / 10}%`))
const now = computed(() => (full.value ? 100 : indeterminate.value ? undefined : Math.round(Math.max(0, Math.min(1, fraction.value)) * 100)))

// The indeterminate bar slides with the Web Animations API (no keyframes needed in the stylesheet). Reduced motion: it stays put.
const fill = ref(null)
let anim = null
function stopAnim() { anim?.cancel(); anim = null }
watch([shown, indeterminate, full, run], () => {
  stopAnim()
  const el = fill.value
  if (!el?.animate || !shown.value || !indeterminate.value || full.value || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  anim = el.animate([{ transform: 'translateX(-100%)' }, { transform: 'translateX(320%)' }], { duration: 1150, iterations: Infinity, easing: 'ease-in-out' })
}, { flush: 'post' })
onBeforeUnmount(() => { clearTimeout(showT); clearTimeout(endT); stopAnim() })
</script>
<template>
  <div v-if="shown" role="progressbar" :aria-label="label" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="now" :aria-valuetext="failed ? 'Failed' : undefined"
    :data-state="failed ? 'failed' : full ? 'done' : 'running'"
    :class="['pointer-events-none inset-x-0 top-0 h-[3px] overflow-hidden transition-opacity duration-300 motion-reduce:transition-none', inline ? 'absolute z-[1]' : 'fixed z-[95]',
      inline && (failed ? 'bg-red-500/15' : 'bg-brand-500/15'), fading ? 'opacity-0' : 'opacity-100']">
    <i ref="fill" :key="run" :style="{ width }"
      :class="['block h-full rounded-r-full transition-[width] duration-200 ease-out motion-reduce:!w-full motion-reduce:transition-none', failed ? 'bg-red-500' : 'bg-brand-500']" />
  </div>
</template>
