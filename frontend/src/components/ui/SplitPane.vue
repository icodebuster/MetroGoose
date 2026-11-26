<script setup>
/**
 * Two panes with a divider you can drag: a list beside a reading pane, a tree beside a form, an editor above a preview.
 * <SplitPane v-model="width" :min="220" :max="480" :min-second="320" collapsible storage-key="inbox" :stack-below="640" class="h-[480px]">
 *   <template #first>list</template><template #second>detail</template>
 * </SplitPane>
 * direction: horizontal (side by side, default) | vertical (one above the other). Give it a height with a class; each pane scrolls on its own.
 * v-model: size of the first pane, a number of px or a percentage string ('40%'). You get back the unit you passed in.
 * min, max: limits for the first pane (px or '%'). min-second: the least the second pane keeps.
 * default-size: the size without a v-model, and what a double-click on the divider returns to.
 * collapsible: dragging past half the minimum, the button on the divider, or Enter collapses the first pane to a narrow rail
 *   that holds the button to bring it back. v-model:collapsed holds that state, and the size it had is kept.
 * storage-key: remembers size and collapsed in localStorage (per browser), and restores them on mount.
 * stack-below: px of the container's own width under which the panes stack at their natural height and the divider goes away.
 * Divider keys: arrows move it by `step` px (Shift: five steps), Home and End go to the limits, Enter collapses or expands.
 * Slots #first and #second, each given { size, collapsed, stacked }. Emits `change` with the size when a drag or a key press ends.
 * Exposes reset(), collapse(), expand() and toggle(). label names the divider for screen readers (default "Resize panes").
 */
import { computed, onBeforeUnmount, onMounted, reactive, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  direction: { type: String, default: 'horizontal' },
  min: { type: [Number, String], default: 120 },
  max: { type: [Number, String], default: null },
  minSecond: { type: [Number, String], default: 120 },
  defaultSize: { type: [Number, String], default: '50%' },
  collapsible: Boolean,
  storageKey: String,
  stackBelow: { type: Number, default: 0 },
  step: { type: Number, default: 16 },
  label: { type: String, default: 'Resize panes' },
})
const model = defineModel({ type: [Number, String] })
const collapsed = defineModel('collapsed', { type: Boolean, default: false })
const emit = defineEmits(['change'])
const id = 'split-pane-' + useId()
const root = ref(null), sep = ref(null)

/* ---- measuring: sizes are CSS px of the container, so they hold at any UI zoom ---- */
const box = reactive({ w: 0, h: 0 })
const horizontal = computed(() => props.direction !== 'vertical')
const stacked = computed(() => horizontal.value && props.stackBelow > 0 && box.w > 0 && box.w < props.stackBelow)
const total = computed(() => Math.max(0, (horizontal.value ? box.w : box.h) - 1)) // less the 1px divider
const isPct = (v) => typeof v === 'string' && v.trim().endsWith('%')
const toPx = (v, fallback) => { const n = parseFloat(v); return v == null || !Number.isFinite(n) ? fallback : isPct(v) ? (n / 100) * total.value : n }
const hi = computed(() => Math.max(0, Math.min(toPx(props.max, Infinity), total.value - toPx(props.minSecond, 0))))
const lo = computed(() => Math.min(Math.max(0, toPx(props.min, 0)), hi.value)) // a container too small for both minimums favours the second pane
const clamp = (px) => Math.min(hi.value, Math.max(lo.value, px))
const raw = computed(() => model.value ?? props.defaultSize)
const px = computed(() => clamp(toPx(raw.value, total.value / 2)))
const isCollapsed = computed(() => props.collapsible && collapsed.value && !stacked.value)
/** Before the first measurement the raw value is used as it is, so the first paint is already close. */
const basis = computed(() => (total.value ? px.value + 'px' : typeof raw.value === 'number' ? raw.value + 'px' : String(raw.value)))
const pct = (v) => (total.value ? Math.round((v / total.value) * 100) : 0)

function measure() { const el = root.value; if (el) { box.w = el.clientWidth; box.h = el.clientHeight } }
let ro = null
onMounted(() => {
  measure()
  if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(measure); ro.observe(root.value) }
  restore()
})
onBeforeUnmount(() => { ro?.disconnect(); endDrag?.() })

/* ---- setting: the parent owns both v-models, so what was set last is kept here and never read back from them ---- */
let latest = null, cNow = collapsed.value
watch(collapsed, (v) => { cNow = v })
const toOut = (p) => (isPct(raw.value) ? `${Math.round((p / (total.value || 1)) * 1000) / 10}%` : Math.round(p))
function setPx(v) {
  const next = toOut(clamp(v))
  latest = next
  if (next !== model.value) model.value = next
}
function setCollapsed(v) { cNow = v; if (collapsed.value !== v) collapsed.value = v }
function done() { persist(); emit('change', latest ?? model.value ?? toOut(px.value)) }

const skey = computed(() => (props.storageKey ? `metrogoose.split.${props.storageKey}` : ''))
function persist() {
  if (!skey.value) return
  try { localStorage.setItem(skey.value, JSON.stringify({ size: latest ?? model.value ?? null, collapsed: cNow })) } catch { /* storage unavailable */ }
}
function restore() {
  if (!skey.value) return
  try {
    const s = JSON.parse(localStorage.getItem(skey.value) || 'null')
    if (!s) return
    if (typeof s.size === 'number' || isPct(s.size)) { latest = s.size; model.value = s.size }
    if (props.collapsible && typeof s.collapsed === 'boolean') setCollapsed(s.collapsed)
  } catch { /* storage unavailable or not ours */ }
}

function collapse() { if (props.collapsible) { setCollapsed(true); persist() } }
function expand() { setCollapsed(false); persist() }
function toggle() { if (cNow) expand(); else collapse() }
function reset() { setCollapsed(false); setPx(toPx(props.defaultSize, total.value / 2)); done() }
defineExpose({ reset, collapse, expand, toggle })

/* ---- dragging ---- */
const RAIL = 28
const dragging = ref(false)
let endDrag = null
function onDown(e) {
  if (e.button > 0) return
  e.preventDefault() // no text selection, no scrolling
  sep.value?.focus({ preventScroll: true })
  // A pointer that moves d screen px moves the divider d / zoom CSS px.
  // A collapsed pane leaves a 28px rail with the divider on its far edge, so a drag out of it starts from 28.
  const wasOpen = !(cNow && props.collapsible)
  const z = currentZoom(), from = horizontal.value ? e.clientX : e.clientY, start = wasOpen ? px.value : RAIL
  let moved = false
  const was = document.body.style.userSelect
  document.body.style.userSelect = 'none'
  const move = (ev) => {
    const d = ((horizontal.value ? ev.clientX : ev.clientY) - from) / z
    if (!moved && Math.abs(d) < 2) return
    moved = true
    dragging.value = true
    const want = start + d
    if (props.collapsible) {
      const c = want < lo.value / 2 // past half the minimum it snaps shut; pulling back opens it again
      if (c !== cNow) { setCollapsed(c); if (c && wasOpen) setPx(start) } // shut: keep the size it had before this drag for when it reopens
      if (c) return
    }
    setPx(want)
  }
  const up = () => {
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', up)
    window.removeEventListener('pointercancel', up)
    document.body.style.userSelect = was
    endDrag = null
    dragging.value = false
    if (moved) done()
  }
  endDrag = up
  window.addEventListener('pointermove', move)
  window.addEventListener('pointerup', up)
  window.addEventListener('pointercancel', up)
}
function onKey(e) {
  const fwd = horizontal.value ? 'ArrowRight' : 'ArrowDown', back = horizontal.value ? 'ArrowLeft' : 'ArrowUp'
  if (e.key === fwd || e.key === back) {
    const d = props.step * (e.shiftKey ? 5 : 1)
    if (cNow && props.collapsible) { if (e.key === fwd) { setCollapsed(false); setPx(lo.value) } }
    else if (e.key === back && props.collapsible && px.value <= lo.value + 0.5) setCollapsed(true) // already at the minimum: one more step shuts it
    else setPx(px.value + (e.key === fwd ? d : -d))
  }
  else if (e.key === 'Home') { setCollapsed(false); setPx(lo.value) }
  else if (e.key === 'End') { setCollapsed(false); setPx(hi.value) }
  else if (e.key === 'Enter' && props.collapsible) setCollapsed(!cNow)
  else return
  e.preventDefault()
  done()
}
const arrow = computed(() => (horizontal.value ? (isCollapsed.value ? 'chevron-right' : 'chevron-left') : isCollapsed.value ? 'chevron-down' : 'chevron-up'))
</script>
<template>
  <div ref="root" :class="['relative flex min-h-0 min-w-0', stacked ? '!h-auto flex-col' : horizontal ? 'flex-row' : 'flex-col', dragging && 'select-none']">
    <div :id="id" data-pane="first" :class="['min-h-0 min-w-0', stacked ? 'w-full overflow-x-auto' : 'shrink-0 grow-0 overflow-auto', isCollapsed && 'hidden']" :style="stacked ? undefined : { flexBasis: basis }">
      <slot name="first" :size="Math.round(px)" :collapsed="isCollapsed" :stacked="stacked" />
    </div>
    <div v-if="stacked" class="h-px shrink-0 bg-line" />
    <!-- The button is a sibling of the separator, not a child: what sits inside a separator is hidden from screen readers. -->
    <div v-else :class="['group/split relative z-[2] shrink-0', isCollapsed ? ['bg-surface-2', horizontal ? 'w-7' : 'h-7'] : horizontal ? 'w-px' : 'h-px']">
      <div ref="sep" role="separator" tabindex="0" :aria-orientation="horizontal ? 'vertical' : 'horizontal'" :aria-label="label" :aria-controls="id"
        :aria-valuenow="isCollapsed ? 0 : pct(px)" :aria-valuemin="collapsible ? 0 : pct(lo)" :aria-valuemax="pct(hi)" :aria-valuetext="isCollapsed ? 'Collapsed' : `${Math.round(px)} pixels`"
        :class="['absolute touch-none bg-line outline-none transition-colors hover:bg-brand-400 focus-visible:bg-brand-500 focus-visible:focus-ring', dragging && '!bg-brand-500',
          horizontal ? 'inset-y-0 right-0 w-px cursor-col-resize' : 'inset-x-0 bottom-0 h-px cursor-row-resize']"
        @pointerdown="onDown" @keydown="onKey" @dblclick="reset">
        <span :class="['absolute touch-none', horizontal ? '-inset-x-[5px] inset-y-0 pointer-coarse:-inset-x-3' : 'inset-x-0 -inset-y-[5px] pointer-coarse:-inset-y-3']" />
        <span aria-hidden="true" :class="['pointer-events-none absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-line-strong transition-colors group-hover/split:bg-brand-500 group-focus-within/split:bg-brand-500',
          horizontal ? 'h-8 w-1' : 'h-1 w-8', dragging && '!bg-brand-500']" />
      </div>
      <button v-if="collapsible" type="button" data-split-collapse :title="isCollapsed ? 'Expand' : 'Collapse'" :aria-label="isCollapsed ? 'Expand the first pane' : 'Collapse the first pane'"
        :aria-expanded="!isCollapsed" :aria-controls="id" @click="toggle"
        :class="['absolute grid size-6 place-items-center rounded-full border border-line-strong bg-surface text-ink-3 shadow-sm transition-opacity hover:border-ink-4 hover:text-ink focus-visible:focus-ring [&_svg]:size-3.5',
          horizontal ? 'left-1/2 top-3 -translate-x-1/2' : 'left-3 top-1/2 -translate-y-1/2',
          !isCollapsed && 'opacity-0 focus-visible:opacity-100 group-hover/split:opacity-100 group-focus-within/split:opacity-100 pointer-coarse:opacity-100']">
        <Icon :name="arrow" />
      </button>
    </div>
    <div data-pane="second" :class="['min-h-0 min-w-0', stacked ? 'w-full overflow-x-auto' : 'flex-1 overflow-auto']">
      <slot name="second" :size="Math.round(px)" :collapsed="isCollapsed" :stacked="stacked" />
    </div>
    <!-- While dragging, a clear layer over the page keeps the resize cursor and stops other things reacting to the pointer. -->
    <div v-if="dragging" :class="['fixed inset-0 z-[90]', horizontal ? 'cursor-col-resize' : 'cursor-row-resize']" />
  </div>
</template>
