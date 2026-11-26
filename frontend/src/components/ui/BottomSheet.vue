<script setup>
/**
 * Bottom sheet: a panel that slides up from the bottom of the screen over a scrim. On a phone it replaces a dropdown menu,
 * a filter panel or a short form; from 640px it can turn into a dialog or a drawer, so one component serves both.
 * <BottomSheet v-model:open="open" title="WO-2291" sub="Reception counter" :snap="['45%', '90%']">
 *   body <template #footer="{ close }"><Btn block variant="primary" @click="close()">Done</Btn></template>
 * </BottomSheet>
 * snap: the heights it rests at, lowest first: px numbers, percentages of the screen ('45%') or 'auto' (as tall as its content, the default).
 *   Dragging the handle or the header up moves to the next height; dragging down moves to the one below, and from the lowest it closes the sheet.
 *   v-model:snap-index says which height it is at (0 is the lowest). It goes back to 0 each time the sheet opens.
 * With more than one height the handle is also a button: Enter or the up and down arrows change the height.
 * Nobody has to drag: there is always a close button, and Esc or a press on the scrim closes it too.
 * persistent: only the close button and your own buttons close it (a choice that must be made).
 * desktop: how it renders at 640px and wider. sheet (default, a centred narrow sheet) | modal (a centred dialog) | drawer (a panel on the right).
 * title, sub, and label (the accessible name when there is no title). width: its width at 640px and wider (default 480px). flush: no padding around the body (lists).
 * Slots: default (the scrolling body), #footer (stays at the bottom, clear of the phone's home bar), #title. Body and footer get { close }.
 * Emits close(reason): 'button' | 'esc' | 'scrim' | 'drag'. It is a modal dialog: focus stays inside and returns to the opener, and the page behind does not scroll.
 */
defineOptions({ inheritAttrs: false })
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import { currentZoom } from '@/lib/display'
import { useDialogTrap } from './useDialogTrap'
const props = defineProps({
  title: String,
  sub: String,
  label: { type: String, default: 'Sheet' },
  snap: { type: Array, default: () => ['auto'] },
  desktop: { type: String, default: 'sheet' },
  persistent: Boolean,
  width: { type: String, default: '480px' },
  flush: Boolean,
})
const open = defineModel('open', { type: Boolean, default: false })
const snapIndex = defineModel('snapIndex', { type: Number, default: 0 })
const emit = defineEmits(['close'])
const uid = 'sheet-' + useId()
const panel = ref(null), bodyEl = ref(null), inner = ref(null)
const { trapTab } = useDialogTrap(open, panel)

/* ---- which shape: a sheet on a phone, and at 640px and wider whatever `desktop` asks for ---- */
const wide = ref(false), vh = ref(800)
let mq = null
const onMq = (e) => { wide.value = e.matches }
const measure = () => { vh.value = window.innerHeight / currentZoom() } // CSS px of the visible screen
onMounted(() => {
  mq = window.matchMedia('(min-width: 640px)')
  wide.value = mq.matches
  mq.addEventListener('change', onMq)
  measure()
  window.addEventListener('resize', measure)
})
onBeforeUnmount(() => { mq?.removeEventListener('change', onMq); window.removeEventListener('resize', measure); endDrag() })
const mode = computed(() => (wide.value && (props.desktop === 'modal' || props.desktop === 'drawer') ? props.desktop : 'sheet'))

/* ---- heights ---- */
const points = computed(() => (props.snap?.length ? props.snap : ['auto']))
const cap = computed(() => Math.max(160, vh.value - 24)) // a sliver of the page always shows above the sheet
const toPx = (s) => (s === 'auto' ? null : Math.min(cap.value, typeof s === 'string' && s.trim().endsWith('%') ? (parseFloat(s) / 100) * vh.value : parseFloat(s) || 0))
/** Height the sheet needs for all of its content, capped at 90% of the screen. Works whatever height it has now. */
function autoPx() {
  const el = panel.value, b = bodyEl.value, c = inner.value
  return el && b && c ? Math.min(vh.value * 0.9, el.offsetHeight - b.clientHeight + c.offsetHeight) : 0
}
const idx = computed(() => Math.min(points.value.length - 1, Math.max(0, snapIndex.value || 0)))
let iNow = 0 // the parent owns snap-index: this is what was set last
watch(idx, (v) => { iNow = v }, { immediate: true })
const drag = reactive({ on: false, h: 0 })
const shift = ref(0) // px the sheet is pulled below its lowest height
const pinned = ref(null) // a px height held for a moment, because CSS cannot animate to or from height: auto
let pinTimer = 0

const panelStyle = computed(() => {
  if (mode.value === 'modal') return { maxWidth: props.width }
  if (mode.value === 'drawer') return { width: props.width, maxWidth: '100%' }
  const s = { maxHeight: cap.value + 'px' }
  if (wide.value) s.maxWidth = props.width
  const h = drag.on ? drag.h : pinned.value ?? toPx(points.value[idx.value])
  if (h != null) s.height = h + 'px'
  else s.maxHeight = Math.min(cap.value, vh.value * 0.9) + 'px'
  if (shift.value) s.transform = `translateY(${shift.value}px)`
  if (drag.on) s.transition = 'none'
  return s
})

/** Move to height i. `from` is the px height to animate from when the sheet is not at rest (the end of a drag). */
async function setSnap(i, from) {
  i = Math.min(points.value.length - 1, Math.max(0, i))
  const el = panel.value
  clearTimeout(pinTimer)
  if (el && mode.value === 'sheet' && (from != null || points.value[iNow] === 'auto' || points.value[i] === 'auto')) {
    pinned.value = from ?? el.offsetHeight
    drag.on = false
    shift.value = 0
    await nextTick()
    void el.offsetHeight // the pinned height is now the starting point of the transition
    if (points.value[i] === 'auto') { pinned.value = autoPx(); pinTimer = setTimeout(() => { pinned.value = null }, 240) }
    else pinned.value = null
  }
  drag.on = false
  shift.value = 0
  iNow = i
  if (snapIndex.value !== i) snapIndex.value = i
}
watch(open, (v) => {
  if (!v) return
  clearTimeout(pinTimer)
  pinned.value = null; shift.value = 0; drag.on = false; iNow = 0
  if (snapIndex.value !== 0) snapIndex.value = 0
})

function dismiss(reason) {
  if (!open.value) return
  open.value = false
  emit('close', reason)
}
const close = () => dismiss('button')

/* ---- dragging the handle or the header ---- */
let g = null, dragged = false
function endDrag() {
  window.removeEventListener('pointermove', onMove)
  window.removeEventListener('pointerup', onUp)
  window.removeEventListener('pointercancel', onUp)
}
function onGrab(e) {
  if (mode.value !== 'sheet' || e.button > 0 || !panel.value) return
  const hit = e.target.closest('button, a, input, textarea, select')
  if (hit && !hit.hasAttribute('data-sheet-handle')) return
  const px = points.value.map((s) => toPx(s) ?? autoPx())
  // A pointer that moves d screen px moves the sheet d / zoom CSS px.
  g = { y: e.clientY, z: currentZoom(), h0: panel.value.offsetHeight, px, min: Math.min(...px), max: Math.max(...px), want: 0, v: 0, ly: e.clientY, lt: performance.now() }
  dragged = false
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
  window.addEventListener('pointercancel', onUp)
}
function onMove(e) {
  if (!g) return
  const dy = (e.clientY - g.y) / g.z
  if (!dragged && Math.abs(dy) < 4) return
  dragged = true
  const now = performance.now()
  if (now - g.lt > 8) { g.v = (e.clientY - g.ly) / g.z / (now - g.lt); g.ly = e.clientY; g.lt = now } // px per ms, down is positive
  g.want = g.h0 - dy
  if (g.want >= g.min) { drag.h = g.want <= g.max ? g.want : g.max + (g.want - g.max) * 0.2; shift.value = 0 }
  else { drag.h = g.min; shift.value = (g.min - g.want) * (props.persistent ? 0.25 : 1) } // a persistent sheet resists and springs back
  drag.on = true
}
function onUp() {
  endDrag()
  const s = g
  g = null
  if (!s || !dragged) return
  setTimeout(() => { dragged = false }, 60) // the click that ends a drag on the handle is not a press of the handle
  const nearest = (h) => s.px.reduce((best, p, i) => (Math.abs(p - h) < Math.abs(s.px[best] - h) ? i : best), 0)
  const from = nearest(s.h0), under = s.min - s.want // how far below its lowest height it was pulled
  // Pulled well below the lowest height, or flicked down from it: away it goes. A flick from a higher one only drops a step.
  if (!props.persistent && (under > Math.min(120, s.min * 0.35) || (s.px[from] === s.min && under > 16 && s.v > 0.5))) { drag.on = false; dismiss('drag'); return }
  const order = s.px.map((_, i) => i).sort((x, y) => s.px[x] - s.px[y]), rank = order.indexOf(from)
  let to = order.indexOf(nearest(s.want - s.v * 180)) // where a flick would carry it ...
  to = Math.max(rank - 1, Math.min(rank + 1, to)) // ... but never more than one height per gesture
  setSnap(order[to], drag.h)
}
function onHandleClick() { if (!dragged) setSnap((iNow + 1) % points.value.length) }
function onHandleKey(e) {
  if (e.key === 'ArrowUp') { e.preventDefault(); if (iNow < points.value.length - 1) setSnap(iNow + 1) }
  else if (e.key === 'ArrowDown') { e.preventDefault(); if (iNow > 0) setSnap(iNow - 1); else if (!props.persistent) dismiss('drag') }
}

/* ---- scrim and keys ---- */
let downOnScrim = false
function onScrimDown(e) { downOnScrim = e.target === e.currentTarget }
function onScrimClick() { if (downOnScrim && !props.persistent) dismiss('scrim') } // a press that began inside the sheet does not count
function onKey(e) {
  e.stopPropagation() // modal: shortcuts of the page behind must not fire while this is open
  if (e.key === 'Escape') { e.preventDefault(); if (!props.persistent) dismiss('esc') }
  else if (e.key === 'Tab') trapTab(e)
}

const FROM = {
  sheet: 'opacity-0 [&>[data-sheet]]:translate-y-full',
  modal: 'opacity-0 [&>[data-sheet]]:translate-y-3 [&>[data-sheet]]:scale-[.98]',
  drawer: 'opacity-0 [&>[data-sheet]]:translate-x-full',
}
const WRAP = { sheet: 'items-end justify-center', modal: 'items-start justify-center overflow-y-auto px-6 pb-6 pt-[72px]', drawer: 'items-stretch justify-end' }
const PANEL = { sheet: 'rounded-t-2xl', modal: 'max-h-[calc(var(--vh)-96px)] rounded-2xl', drawer: 'h-[var(--vh)]' }
</script>
<template>
  <Teleport to="body">
    <Transition :enter-from-class="FROM[mode]" enter-active-class="transition-opacity duration-200 motion-reduce:transition-none motion-reduce:duration-0" :leave-to-class="FROM[mode]" leave-active-class="transition-opacity duration-200 motion-reduce:transition-none motion-reduce:duration-0">
      <div v-if="open" :class="['fixed inset-0 z-[60] flex bg-[rgba(16,24,40,.48)] dark:bg-black/65', WRAP[mode]]" @pointerdown="onScrimDown" @click.self="onScrimClick" @keydown="onKey">
        <div ref="panel" v-bind="$attrs" data-sheet :data-mode="mode" role="dialog" aria-modal="true" :aria-labelledby="title || $slots.title ? `${uid}-t` : undefined" :aria-label="title || $slots.title ? undefined : label" tabindex="-1"
          :class="['flex min-h-0 w-full flex-col bg-surface shadow-xl outline-none transition-[height,transform,translate,scale] duration-200 ease-out motion-reduce:transition-none dark:ring-1 dark:ring-line', PANEL[mode]]" :style="panelStyle">
          <div v-if="mode === 'sheet'" class="flex shrink-0 cursor-grab touch-none select-none justify-center pb-1 pt-2.5 active:cursor-grabbing" @pointerdown="onGrab">
            <button v-if="points.length > 1" type="button" data-sheet-handle :aria-label="`Sheet height ${idx + 1} of ${points.length}. Press Enter or the up and down arrows to change it`"
              class="-my-1.5 cursor-grab rounded-full px-3 py-2.5 focus-visible:focus-ring active:cursor-grabbing" @click="onHandleClick" @keydown="onHandleKey">
              <span class="block h-1 w-9 rounded-full bg-line-strong" />
            </button>
            <span v-else data-sheet-handle aria-hidden="true" class="block h-1 w-9 rounded-full bg-line-strong" />
          </div>
          <header :class="['flex shrink-0 items-start gap-3 pl-5 pr-3 max-sm:pl-4 max-sm:pr-2', mode === 'sheet' ? 'touch-none select-none pb-2.5 pt-1' : 'pb-3 pt-4']" @pointerdown="onGrab">
            <div class="min-w-0 flex-1 py-1">
              <h2 :id="`${uid}-t`" class="text-[16px] font-semibold leading-6 tracking-[-0.01em] text-ink [overflow-wrap:anywhere]"><slot name="title">{{ title }}</slot></h2>
              <p v-if="sub" class="mt-0.5 text-[13px] leading-[18px] text-ink-3">{{ sub }}</p>
            </div>
            <Btn variant="ghost" icon="x" title="Close" data-sheet-close @click="dismiss('button')" />
          </header>
          <div ref="bodyEl" data-sheet-body class="min-h-0 flex-1 overflow-y-auto overscroll-contain">
            <div ref="inner" :class="[!flush && 'px-5 max-sm:px-4', $slots.footer ? !flush && 'pb-4' : flush ? 'pb-[env(safe-area-inset-bottom)]' : 'pb-[max(20px,env(safe-area-inset-bottom))]']">
              <slot :close="close" />
            </div>
          </div>
          <footer v-if="$slots.footer" class="flex shrink-0 flex-wrap items-center justify-end gap-2 border-t border-line px-5 pb-[max(12px,env(safe-area-inset-bottom))] pt-3 max-sm:px-4">
            <slot name="footer" :close="close" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
