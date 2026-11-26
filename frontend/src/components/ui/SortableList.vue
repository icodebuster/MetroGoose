<script setup>
/**
 * Drag to reorder a list: pipeline stages, quote sections, checklist steps, table columns.
 * <SortableList v-model="stages" numbered bordered @move="({ item, to }) => toast(`${item.label} is now stage ${to + 1}`)">
 *   <template #item="{ item, index, dragging }">{{ item.label }}</template>
 * </SortableList>
 * v-model: the array (objects or strings). A drop writes the new order back. item-key: the unique field of each item (default id).
 * Without the #item slot a row shows the item's name. item-label: the field, or a function, that names an item for screen readers.
 * handle (default true): a row drags from its grip only. :handle="false": the whole row drags once the pointer has moved a few px,
 * so clicks and controls inside it still work; on a touch screen the page then cannot be scrolled from a row.
 * numbered: 1, 2, 3 before each row, renumbered while dragging. buttons: small up / down buttons too, for people who cannot drag.
 * bordered: a frame around the list, for use outside a Card. disabled: fixed order, grips muted. #empty shows when the array is empty.
 * Keyboard, on the grip: Space or Enter picks the row up, Up / Down (Home / End) move it, Space or Enter drops it, Esc puts it back.
 * Every step is announced to screen readers. Emits move { from, to, item } after a drop that changed the order.
 */
import { computed, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  itemKey: { type: String, default: 'id' },
  itemLabel: { type: [String, Function], default: 'label' },
  handle: { type: Boolean, default: true },
  disabled: Boolean,
  numbered: Boolean,
  buttons: Boolean,
  bordered: Boolean,
  label: { type: String, default: 'Reorderable list' },
})
const model = defineModel({ type: Array, default: () => [] })
const emit = defineEmits(['move'])
const hintId = 'sort-' + useId()
const list = ref(null)
// The lift: { key, from, to, dy, h, min, max, mode: 'pointer' | 'keys' | 'nudge', settle, part }. Nothing moves in the DOM until the drop:
// the lifted row follows with a transform and the rows it passes slide by its height, so Esc only has to forget the lift.
const drag = ref(null)
const raised = ref(null) // key of the row drawn above the others (it keeps that while it slides home)
const still = ref(false) // transitions off for the frame in which a drop re-orders the DOM
const live = ref('')
let ptr = null, timer = null, lower = null

const items = computed(() => model.value || [])
const count = () => items.value.length
const keyOf = (it) => (it !== null && typeof it === 'object' ? it[props.itemKey] : it)
const nameOf = (it) => String(typeof props.itemLabel === 'function' ? props.itemLabel(it) : it !== null && typeof it === 'object' ? it[props.itemLabel] ?? it.label ?? it.name ?? it.title ?? keyOf(it) : it)
const rowEls = () => [...(list.value?.children || [])]
const rowOf = (key) => rowEls()[items.value.findIndex((it) => keyOf(it) === key)]
const sum = (a, from, to) => { let s = 0; for (let k = from; k < to; k++) s += a[k]; return s }
const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi))
const reduced = () => !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
function say(msg) { live.value = ''; nextTick(() => { live.value = msg }) } // emptied first, so the same words are read again

/** Where row i sits while something is lifted: the numbers and the slot's index follow the drag. */
function pos(i) {
  const d = drag.value
  if (!d) return i
  return i === d.from ? d.to : d.from < i && i <= d.to ? i - 1 : d.to <= i && i < d.from ? i + 1 : i
}
function shift(i) {
  const d = drag.value
  if (!d) return undefined
  const y = i === d.from ? d.dy : d.from < i && i <= d.to ? -d.h[d.from] : d.to <= i && i < d.from ? d.h[d.from] : 0
  return y ? { transform: `translateY(${y}px)` } : undefined
}
/** How far the lifted row has to travel to sit in its new place. */
const landing = (d) => (d.to > d.from ? sum(d.h, d.from + 1, d.to + 1) : -sum(d.h, d.to, d.from))

function begin(i, mode) {
  // Row heights in CSS px of the zoomed page (rects are in screen px). Heights ignore translateY, so a row still sliding home measures right.
  const z = currentZoom()
  const h = rowEls().map((el) => el.getBoundingClientRect().height / z)
  clearTimeout(lower)
  raised.value = keyOf(items.value[i])
  drag.value = { key: raised.value, from: i, to: i, dy: 0, h, min: -sum(h, 0, i), max: sum(h, i + 1, h.length), mode, settle: false }
}
function commit(refocus = true) {
  const d = drag.value
  clearTimeout(timer); release()
  if (!d) return
  // Re-ordering moves the row in the DOM, which drops focus: note which control had it and give it back afterwards.
  // An up / down button that reached the end is disabled mid-slide and has lost focus already, so it names itself (d.part).
  const active = document.activeElement
  const part = refocus === false ? null : rowOf(d.key)?.contains(active) ? active.dataset.part : d.part && (!active || active === document.body) ? d.part : null
  const n = count(), item = items.value[d.from]
  still.value = true; drag.value = null; raised.value = null
  if (d.to !== d.from) {
    const next = items.value.slice()
    next.splice(d.to, 0, next.splice(d.from, 1)[0])
    model.value = next
    emit('move', { from: d.from, to: d.to, item })
  }
  say(d.mode === 'nudge' ? `${nameOf(item)} moved to position ${d.to + 1} of ${n}` : `Dropped at position ${d.to + 1} of ${n}`)
  nextTick(() => {
    void list.value?.offsetHeight // the new order is laid out without transitions before they come back on
    still.value = false
    if (part) focusPart(d.key, part)
  })
}
function cancel() {
  clearTimeout(timer); release()
  if (!drag.value) return
  drag.value = null
  lower = setTimeout(() => { raised.value = null }, 220)
  say('Cancelled')
}
function focusPart(key, part) {
  const row = rowOf(key)
  if (!row) return
  let el = row.dataset.part === part ? row : row.querySelector(`[data-part="${part}"]`)
  if (el?.disabled) el = row.querySelector(`[data-part="${part === 'up' ? 'down' : 'up'}"]`) // the row reached an end
  el?.focus({ preventScroll: true })
}

/* Pointer (mouse, touch, pen) */
const INTERACTIVE = 'button, a, input, select, textarea, label, [role="button"], [role="checkbox"], [role="switch"], [contenteditable="true"]'
function scrollParent(el) {
  for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
    const o = getComputedStyle(p).overflowY
    if ((o === 'auto' || o === 'scroll') && p.scrollHeight > p.clientHeight) return p
  }
  return null
}
function onDown(e, i) {
  if (props.disabled || drag.value || count() < 2 || (e.pointerType === 'mouse' && e.button !== 0)) return
  if (!props.handle && e.target.closest(INTERACTIVE)) return
  ptr = { i, id: e.pointerId, y0: e.clientY, y: e.clientY, top0: list.value.getBoundingClientRect().top, scroller: scrollParent(list.value), raf: 0 }
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
  window.addEventListener('pointercancel', cancel)
  window.addEventListener('keydown', onEsc, true)
  window.addEventListener('scroll', track, true)
  if (props.handle) lift(i)
}
function release() {
  if (!ptr) return
  cancelAnimationFrame(ptr.raf)
  window.removeEventListener('pointermove', onMove)
  window.removeEventListener('pointerup', onUp)
  window.removeEventListener('pointercancel', cancel)
  window.removeEventListener('keydown', onEsc, true)
  window.removeEventListener('scroll', track, true)
  ptr = null
}
function lift(i) {
  begin(i, 'pointer')
  say(`Picked up ${nameOf(items.value[i])}, position ${i + 1} of ${count()}`)
  ptr.raf = requestAnimationFrame(edgeScroll)
}
function onMove(e) {
  if (!ptr || e.pointerId !== ptr.id) return
  ptr.y = e.clientY
  if (!drag.value) { if (Math.abs(ptr.y - ptr.y0) < 4) return; lift(ptr.i) }
  track()
}
function track() {
  const d = drag.value
  if (!ptr || !d || d.mode !== 'pointer' || d.settle) return
  // Screen px to CSS px of the zoomed page. The list may also have scrolled under the pointer since the press.
  const scrolled = list.value.getBoundingClientRect().top - ptr.top0
  const dy = clamp((ptr.y - ptr.y0 - scrolled) / currentZoom(), d.min, d.max)
  // The row takes a neighbour's place once its leading edge passes the middle of that neighbour.
  const dir = dy > 0 ? 1 : -1
  let to = d.from, edge = 0
  for (let k = d.from + dir; k >= 0 && k < d.h.length && Math.abs(dy) > edge + d.h[k] / 2; k += dir) { to = k; edge += d.h[k] }
  d.dy = dy; d.to = to
}
// Near the top or bottom edge of whatever scrolls, a drag scrolls it, so a long list can be crossed in one go.
function edgeScroll() {
  const d = drag.value
  if (!ptr || !d) return
  const EDGE = 56
  const box = ptr.scroller ? ptr.scroller.getBoundingClientRect() : { top: 0, bottom: window.innerHeight }
  const over = ptr.y < box.top + EDGE ? ptr.y - box.top - EDGE : ptr.y > box.bottom - EDGE ? ptr.y - box.bottom + EDGE : 0
  if (!d.settle && ((over < 0 && d.dy > d.min) || (over > 0 && d.dy < d.max))) { (ptr.scroller || window).scrollBy(0, clamp(over, -EDGE, EDGE) / 4); track() }
  ptr.raf = requestAnimationFrame(edgeScroll)
}
function onUp(e) {
  if (!ptr || e.pointerId !== ptr.id) return
  const d = drag.value
  release()
  if (d?.mode !== 'pointer') return
  // Glide the last few px into the slot, then re-order.
  const y = landing(d)
  if (reduced() || Math.abs(d.dy - y) < 1) return commit()
  d.settle = true; d.dy = y
  timer = setTimeout(commit, 180)
}
function onEsc(e) { if (e.key === 'Escape' && drag.value) { e.preventDefault(); e.stopPropagation(); cancel() } }

/* Keyboard, on the grip (or on the row when there is no grip) */
function onKey(e, i) {
  if (props.disabled || (!props.handle && e.target !== e.currentTarget)) return
  const d = drag.value, n = count(), toggle = e.key === ' ' || e.key === 'Enter'
  if (!d) {
    if (!toggle || n < 2) return
    e.preventDefault()
    if (e.repeat) return
    begin(i, 'keys')
    say(`Picked up ${nameOf(items.value[i])}, position ${i + 1} of ${n}`)
    return
  }
  if (d.mode !== 'keys') return
  if (toggle) { e.preventDefault(); if (!e.repeat) commit() }
  else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cancel() }
  else if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
    e.preventDefault()
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : clamp(d.to + (e.key === 'ArrowDown' ? 1 : -1), 0, n - 1)
    if (to === d.to) return
    d.to = to; d.dy = landing(d)
    say(`Moved to position ${to + 1} of ${n}`)
    setTimeout(() => rowOf(d.key)?.scrollIntoView({ block: 'nearest' }), reduced() ? 0 : 210)
  }
}
// Focus leaving a lifted row (Tab, a click elsewhere) drops it where it is.
function onBlur() { if (drag.value?.mode === 'keys') commit(false) }

/* Up / down buttons: the same lift, one step, dropped as soon as the slide ends */
function nudge(key, dir) {
  if (props.disabled) return
  if (drag.value) { commit(); nextTick(() => nudge(key, dir)); return } // a quick second click lands the first move at once
  const i = items.value.findIndex((it) => keyOf(it) === key), to = i + dir
  if (i < 0 || to < 0 || to >= count()) return
  begin(i, 'nudge')
  const d = drag.value
  d.to = to; d.dy = landing(d); d.part = dir < 0 ? 'up' : 'down'
  if (reduced()) commit()
  else timer = setTimeout(commit, 180)
}

watch(() => items.value.length, () => { if (drag.value) cancel() })
watch(() => props.disabled, (v) => { if (v) cancel() })
onBeforeUnmount(() => { clearTimeout(timer); clearTimeout(lower); release() })

const isUp = (item) => raised.value !== null && keyOf(item) === raised.value
const isLifted = (i) => !!drag.value && drag.value.from === i && drag.value.mode !== 'nudge'
const NUDGE = 'grid size-6 place-items-center rounded-md text-ink-4 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:opacity-30 disabled:hover:bg-transparent disabled:hover:text-ink-4 [&_svg]:size-4'
</script>
<template>
  <div :class="['relative min-w-0', bordered && 'rounded-xl border border-line bg-surface', drag?.mode === 'pointer' && 'select-none']">
    <component :is="numbered ? 'ol' : 'ul'" v-if="items.length" ref="list" role="list" :aria-label="label" class="flex flex-col">
      <!-- The line between rows is an inset shadow, not a border, so every row measures the same wherever it sits. -->
      <li v-for="(item, i) in items" :key="keyOf(item)" :data-key="keyOf(item)" :data-part="handle ? undefined : 'row'" :style="shift(i)"
        :tabindex="!handle && !disabled ? 0 : undefined" :aria-roledescription="handle ? undefined : 'sortable item'" :aria-describedby="handle || disabled ? undefined : hintId"
        :class="['flex items-center gap-2.5 px-3 py-2.5 text-[13.5px] text-ink-2 transition-[transform,box-shadow] duration-200 ease-out motion-reduce:transition-none',
          isLifted(i) ? 'rounded-lg shadow-lg ring-1 ring-brand-500/60 dark:bg-surface-3' : pos(i) > 0 && 'shadow-[inset_0_1px_0_var(--color-line)]',
          isUp(item) && 'relative z-10 bg-surface', (still || (isLifted(i) && drag.mode === 'pointer' && !drag.settle)) && '!transition-none',
          !handle && !disabled && 'cursor-grab touch-none select-none outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand-500/60']"
        @pointerdown="!handle && onDown($event, i)" @keydown="!handle && onKey($event, i)" @blur="!handle && onBlur()">
        <button v-if="handle" type="button" data-part="handle" :disabled="disabled" :aria-label="`Reorder ${nameOf(item)}`" :aria-describedby="hintId" :aria-pressed="isLifted(i)"
          :title="disabled ? undefined : 'Drag to reorder'" @pointerdown="onDown($event, i)" @keydown="onKey($event, i)" @blur="onBlur"
          :class="['-ml-1 grid size-7 shrink-0 cursor-grab touch-none select-none place-items-center rounded-md text-ink-4 hover:bg-surface-3 hover:text-ink-2 focus-visible:focus-ring active:cursor-grabbing disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent disabled:hover:text-ink-4 [&_svg]:size-4', isLifted(i) && 'text-brand-600']">
          <Icon name="grip" />
        </button>
        <span v-if="numbered" aria-hidden="true" class="num grid size-6 shrink-0 place-items-center rounded-full bg-surface-3 text-xs font-semibold text-ink-3">{{ pos(i) + 1 }}</span>
        <div class="min-w-0 flex-1"><slot name="item" :item="item" :index="pos(i)" :dragging="isLifted(i)"><span class="block truncate font-medium text-ink">{{ nameOf(item) }}</span></slot></div>
        <span v-if="buttons" class="flex shrink-0 items-center">
          <button type="button" data-part="up" title="Move up" :aria-label="`Move ${nameOf(item)} up`" :disabled="disabled || pos(i) === 0" :class="NUDGE" @click="nudge(keyOf(item), -1)"><Icon name="chevron-up" /></button>
          <button type="button" data-part="down" title="Move down" :aria-label="`Move ${nameOf(item)} down`" :disabled="disabled || pos(i) === items.length - 1" :class="NUDGE" @click="nudge(keyOf(item), 1)"><Icon name="chevron-down" /></button>
        </span>
      </li>
    </component>
    <div v-else class="px-4 py-6 text-center text-[13px] text-ink-3"><slot name="empty">Nothing to reorder yet.</slot></div>
    <span :id="hintId" class="sr-only">Press Space or Enter to pick up, the arrow keys to move, Space or Enter to drop, Escape to cancel.</span>
    <span class="sr-only" aria-live="assertive" aria-atomic="true">{{ live }}</span>
  </div>
</template>
