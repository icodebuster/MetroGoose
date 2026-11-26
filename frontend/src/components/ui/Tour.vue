<script setup>
/**
 * Guided tour: walks a person through the real page, one highlighted element at a time.
 * <Tour v-model:open="touring" :steps="[{ target: '#new-quote', title: 'Start a quote', text: 'Every quote starts here.', placement: 'bottom' }]" storage-key="metrogoose.tour.quotes" @finish="done" />
 * steps: [{ target, title, text, placement? }]. target: a CSS selector, an element, a template ref, or a function that returns an element.
 *   A step with no target sits in the middle of the screen, for a welcome or a closing word.
 *   A step whose target is not on the page (or is hidden) is skipped, and "2 of 4" counts only the steps that can be shown.
 *   placement: bottom (default) | top | left | right. The card moves to another side when it does not fit, and is always kept inside the window.
 * v-model:open starts and ends it. v-model:step is the index, in `steps`, of the step shown; it goes back to 0 when the tour ends,
 *   so the next opening starts at the beginning. Set both to open at a later step.
 * The page is dimmed except for the target, which is scrolled into view when it is off screen. The page cannot be clicked while the tour is open.
 * The cut-out and the card follow the target when the page scrolls or resizes, at any UI zoom.
 * Next becomes Done on the last step and emits `finish`. Skip, and Esc, emit `skip` with the index of the step they left from.
 * Keys: Right and Left arrows move between steps, Esc ends the tour. Focus stays in the card and goes back to where it was afterwards.
 * storage-key: remembers in localStorage that the tour was finished or skipped. auto: opens by itself when mounted, unless that is remembered
 *   (without a storage-key it opens on every mount). v-model:open and start() always open it, whatever is remembered.
 * Exposes start(step = 0), reset() (forget what is remembered) and seen() (is it remembered?).
 * padding: space between the target and the edge of the cut-out (default 6).
 * Slot: default="{ step, index }" replaces the text of a step. With reduced motion nothing slides or scrolls smoothly.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, useId, watch } from 'vue'
import Btn from './Btn.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  steps: { type: Array, required: true },
  storageKey: String,
  auto: Boolean,
  padding: { type: Number, default: 6 },
})
const open = defineModel('open', { type: Boolean, default: false })
const step = defineModel('step', { type: Number, default: 0 })
const emit = defineEmits(['finish', 'skip'])
const uid = 'tour-' + useId()
const card = ref(null)
const on = ref(false) // the tour is running
const shown = ref(-1) // index of the step on screen (kept while the card fades out)
const target = shallowRef(null) // its element; null for a step shown in the middle
const hole = ref(null) // the cut-out, in CSS px of the (possibly zoomed) page
const pos = ref({ left: '0px', top: '0px' })
const side = ref('bottom')
const arrow = ref({})
const glide = ref(false) // slide to the next target; off while following a scroll, so nothing lags behind the page
const count = ref({ n: 1, of: 1 })
let opener = null, ro = null, glideTimer = 0, from = null
const current = computed(() => props.steps[shown.value] || {})
const last = computed(() => count.value.n >= count.value.of)
const reduced = () => !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi))
const px = (n) => Math.round(n) + 'px'

/** The element a step points at. null: the step has no target (shown in the middle). false: it has one, but it is not on the page. */
function find(s) {
  let t = s?.target
  if (typeof t === 'function') t = t()
  if (t && typeof t === 'object' && !(t instanceof Element) && 'value' in t) t = t.value // a ref
  if (t == null || t === '') return null
  if (typeof t === 'string') { try { t = document.querySelector(t) } catch { t = null } }
  t = t?.$el || t // a component
  if (!(t instanceof Element) || !t.isConnected) return false
  const r = t.getBoundingClientRect()
  return r.width || r.height ? t : false
}

/* ---- remembering ---- */
function seen() { if (!props.storageKey) return false; try { return !!localStorage.getItem(props.storageKey) } catch { return false } }
function remember(how) { if (props.storageKey) try { localStorage.setItem(props.storageKey, how) } catch { /* storage unavailable */ } }
function reset() { if (props.storageKey) try { localStorage.removeItem(props.storageKey) } catch { /* storage unavailable */ } }

/* ---- moving between steps ---- */
function show(i) {
  const el = find(props.steps[i]) || null, moving = shown.value >= 0
  shown.value = i; target.value = el
  const ok = props.steps.map((s, k) => k === i || find(s) !== false)
  count.value = { n: ok.slice(0, i + 1).filter(Boolean).length, of: ok.filter(Boolean).length }
  clearTimeout(glideTimer)
  glide.value = moving && !reduced()
  glideTimer = setTimeout(() => { glide.value = false }, 320)
  if (el) {
    // Only scroll when the target is not comfortably in view: a tour that re-centres the page on every step is hard to follow.
    const r = el.getBoundingClientRect(), z = currentZoom()
    if (r.top < 72 * z || r.bottom > window.innerHeight - 24 * z || r.left < 0 || r.right > window.innerWidth) el.scrollIntoView({ block: 'center', inline: 'nearest', behavior: reduced() ? 'auto' : 'smooth' })
  }
  ro?.disconnect()
  nextTick(() => {
    place()
    if (typeof ResizeObserver !== 'undefined' && card.value) { ro = new ResizeObserver(place); ro.observe(card.value); if (el) ro.observe(el) }
    if (!card.value?.contains(document.activeElement)) (card.value?.querySelector('[data-tour-next]') || card.value)?.focus({ preventScroll: true })
  })
}
/** Show step i, or the nearest one after it (dir 1) or before it (dir -1) whose target is on the page. */
function go(i, dir = 1) {
  let k = i
  while (k >= 0 && k < props.steps.length && find(props.steps[k]) === false) k += dir
  if (k >= props.steps.length) return shown.value >= 0 ? finish() : (open.value = false) // past the last one: done, or nothing could be shown at all
  if (k < 0) return
  if (step.value !== k) step.value = k
  show(k)
}
const next = () => go(shown.value + 1, 1)
const back = () => go(shown.value - 1, -1)
function finish() { remember('finished'); open.value = false; emit('finish') }
function skip() { const i = shown.value; remember('skipped'); open.value = false; emit('skip', i) }
function start(i = 0) {
  if (on.value) return go(i, 1)
  from = i; open.value = true
}

/* ---- placing the cut-out and the card: rects and the viewport in CSS px of the zoomed page, as usePopover and Tooltip do ---- */
const OPP = { top: 'bottom', bottom: 'top', left: 'right', right: 'left' }
const GAP = 12, EDGE = 8
function place() {
  const c = card.value
  if (!c || !on.value) return
  const z = currentZoom(), vw = window.innerWidth / z, vh = window.innerHeight / z
  const cb = c.getBoundingClientRect(), w = cb.width / z, h = cb.height / z
  const el = target.value
  if (!el?.isConnected) {
    hole.value = null; side.value = 'center'; arrow.value = {}
    pos.value = { left: px(Math.max(EDGE, (vw - w) / 2)), top: px(Math.max(EDGE, (vh - h) / 2)) }
    return
  }
  const t = el.getBoundingClientRect(), p = props.padding
  const r = { left: t.left / z - p, top: t.top / z - p, right: t.right / z + p, bottom: t.bottom / z + p }
  hole.value = { left: px(r.left), top: px(r.top), width: px(r.right - r.left), height: px(r.bottom - r.top) }
  const room = { top: r.top - GAP - EDGE, bottom: vh - r.bottom - GAP - EDGE, left: r.left - GAP - EDGE, right: vw - r.right - GAP - EDGE }
  const fits = (s) => (s === 'top' || s === 'bottom' ? room[s] >= h : room[s] >= w)
  const want = current.value.placement in OPP ? current.value.placement : 'bottom'
  // The side asked for, then its opposite, then the other two. When nothing fits (a phone, a huge target) it goes above or below,
  // whichever has more room, and is kept on screen even if that covers part of the target.
  const s = [want, OPP[want], 'bottom', 'top', 'right', 'left'].find(fits) || (room.bottom >= room.top ? 'bottom' : 'top')
  const cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2
  let left, top
  if (s === 'top' || s === 'bottom') {
    left = clamp(cx - w / 2, EDGE, Math.max(EDGE, vw - w - EDGE))
    top = clamp(s === 'top' ? r.top - GAP - h : r.bottom + GAP, EDGE, Math.max(EDGE, vh - h - EDGE))
    arrow.value = { left: px(clamp(cx - left, 18, w - 18)) }
  } else {
    top = clamp(cy - h / 2, EDGE, Math.max(EDGE, vh - h - EDGE))
    left = clamp(s === 'left' ? r.left - GAP - w : r.right + GAP, EDGE, Math.max(EDGE, vw - w - EDGE))
    arrow.value = { top: px(clamp(cy - top, 18, h - 18)) }
  }
  side.value = s
  pos.value = { left: px(left), top: px(top) }
}

/* ---- keys and focus ---- */
function onKey(e) {
  if (!on.value || shown.value < 0) return
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target?.tagName || '') || e.target?.isContentEditable
  if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); skip() }
  else if (e.key === 'ArrowRight' && !typing) { e.preventDefault(); if (!last.value) next() }
  else if (e.key === 'ArrowLeft' && !typing) { e.preventDefault(); back() }
  else if (e.key === 'Tab') {
    const els = [...(card.value?.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])') || [])]
    const i = els.indexOf(document.activeElement)
    e.preventDefault()
    ;(els[(i + (e.shiftKey ? -1 : 1) + els.length) % els.length] || card.value)?.focus()
  }
}
// Focus that lands outside the card (a script, a screen reader's own navigation) is brought back.
function onFocusIn(e) { if (on.value && card.value && !card.value.contains(e.target)) (card.value.querySelector('[data-tour-next]') || card.value).focus({ preventScroll: true }) }
function begin() {
  if (on.value) return
  opener = document.activeElement
  on.value = true; shown.value = -1
  document.addEventListener('keydown', onKey, true)
  document.addEventListener('focusin', onFocusIn)
  window.addEventListener('scroll', place, true)
  window.addEventListener('resize', place)
  const i = from ?? step.value
  from = null
  go(clamp(i || 0, 0, Math.max(0, props.steps.length - 1)), 1)
}
function end(refocus = true) {
  if (!on.value) return
  on.value = false
  document.removeEventListener('keydown', onKey, true)
  document.removeEventListener('focusin', onFocusIn)
  window.removeEventListener('scroll', place, true)
  window.removeEventListener('resize', place)
  ro?.disconnect(); ro = null
  clearTimeout(glideTimer)
  if (step.value !== 0) step.value = 0
  const backTo = opener
  opener = null
  // After the key press that closed it has finished, so an Enter or Esc does not also land on what gets focus.
  if (refocus && backTo?.isConnected) setTimeout(() => backTo.focus?.({ preventScroll: true }), 0)
}
watch(open, (v) => { if (v) begin(); else end() })
watch(step, (v) => { if (on.value && shown.value >= 0 && v !== shown.value) go(v, v > shown.value ? 1 : -1) })
watch(() => props.steps, () => { if (on.value && shown.value >= 0) go(Math.min(shown.value, props.steps.length - 1), 1) })
onMounted(() => {
  if (open.value) begin()
  else if (props.auto && !seen()) open.value = true
})
onBeforeUnmount(() => { end(false); target.value = null })
defineExpose({ start, reset, seen })

const ARROW = {
  bottom: '-top-[7px] -translate-x-1/2 border-l border-t',
  top: '-bottom-[7px] -translate-x-1/2 border-b border-r',
  right: '-left-[7px] -translate-y-1/2 border-b border-l',
  left: '-right-[7px] -translate-y-1/2 border-r border-t',
}
const GLIDE = 'transition-[left,top,width,height] duration-200 ease-out motion-reduce:transition-none'
</script>
<template>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-100 motion-reduce:transition-none">
      <!-- The layer covers the page, so nothing under it can be clicked. A press on it must not take focus out of the card. -->
      <div v-if="on && shown >= 0" data-tour class="fixed inset-0 z-[85]" @mousedown.self.prevent>
        <!-- The dim is one box the size of the target whose shadow covers everything else: a cut-out with round corners that can slide. -->
        <div v-if="hole" data-tour-hole :style="hole" :class="['pointer-events-none fixed rounded-lg shadow-[0_0_0_9999px_rgba(16,24,40,.55)] ring-2 ring-brand-500 dark:shadow-[0_0_0_9999px_rgba(0,0,0,.7)]', glide && GLIDE]" />
        <div v-else class="pointer-events-none absolute inset-0 bg-[rgba(16,24,40,.55)] dark:bg-black/70" />
        <div ref="card" data-tour-card role="dialog" aria-modal="true" :aria-labelledby="`${uid}-title`" :aria-describedby="`${uid}-text`" tabindex="-1" :data-side="side" :style="pos"
          :class="['fixed w-[320px] max-w-[calc(100vw/var(--z)-16px)] rounded-xl border border-line bg-surface p-4 shadow-xl outline-none dark:border-line-strong', glide && GLIDE]">
          <div aria-live="polite">
            <h3 :id="`${uid}-title`" class="text-[14.5px] font-semibold leading-5 text-ink [overflow-wrap:anywhere]">{{ current.title }}</h3>
            <div :id="`${uid}-text`" class="mt-1 text-[13px] leading-[19px] text-ink-2 [overflow-wrap:anywhere]"><slot :step="current" :index="shown">{{ current.text }}</slot></div>
          </div>
          <div class="mt-3.5 flex flex-wrap items-center gap-x-1.5 gap-y-2">
            <span data-tour-count class="num text-[12px] font-medium text-ink-3"><span class="sr-only">Step </span>{{ count.n }} of {{ count.of }}</span>
            <span class="flex-1" />
            <Btn v-if="!last" size="sm" variant="ghost" data-tour-skip @click="skip">Skip</Btn>
            <Btn v-if="count.n > 1" size="sm" data-tour-back @click="back">Back</Btn>
            <Btn size="sm" variant="primary" data-tour-next @click="last ? finish() : next()">{{ last ? 'Done' : 'Next' }}</Btn>
          </div>
          <i v-if="ARROW[side]" aria-hidden="true" :class="['absolute size-3 rotate-45 border-line bg-surface dark:border-line-strong', ARROW[side]]" :style="arrow" />
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
