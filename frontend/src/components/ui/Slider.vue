<script setup>
/**
 * Slider for one value, or a range when v-model is an array: two thumbs that cannot cross.
 * <Slider v-model="margin" :min="0" :max="50" :step="0.5" :format="(v) => v + '%'" label="Target margin" />
 * <Slider v-model="budget" :min="0" :max="500000" :step="5000" :marks="[0, 250000, 500000]" :format="moneyShort" label="Budget" />
 * marks: numbers or { value, label } shown under the track. ticks: a dot at every step. format: used for labels, the tooltip and aria-valuetext.
 * tooltip: 'auto' (while dragging, hovered or keyboard focused) | 'always' | 'never'. min-gap: smallest distance between the two thumbs.
 * Keyboard: arrows step (Shift x10), Page up / down step 10% of the range, Home / End. Emits `change` when a drag or key press ends.
 * label names the slider for screen readers; labels: ['Minimum budget', 'Maximum budget'] names each range thumb.
 */
import { computed, onBeforeUnmount, ref } from 'vue'
const props = defineProps({
  min: { type: Number, default: 0 }, max: { type: Number, default: 100 }, step: { type: Number, default: 1 },
  marks: { type: Array, default: () => [] }, ticks: Boolean, format: { type: Function, default: (v) => String(v) },
  tooltip: { type: String, default: 'auto' }, minGap: { type: Number, default: 0 }, label: String, labels: Array, disabled: Boolean,
})
const model = defineModel({ type: [Number, Array], default: 0 })
const emit = defineEmits(['change'])

const range = computed(() => Array.isArray(model.value))
const vals = computed(() => (range.value ? model.value.slice(0, 2).map(Number).sort((a, b) => a - b) : [Number(model.value ?? props.min)]))
const span = computed(() => props.max - props.min || 1)
const dec = (n) => (String(n).split('.')[1] || '').length
const clampAll = (v) => Math.min(props.max, Math.max(props.min, v))
const pct = (v) => ((clampAll(v) - props.min) / span.value) * 100
function snap(v) {
  if (v >= props.max) return props.max // reachable even when max is not a whole number of steps from min
  if (v <= props.min) return props.min
  const s = Math.round((v - props.min) / props.step) * props.step + props.min
  return clampAll(Number(s.toFixed(Math.max(dec(props.step), dec(props.min)))))
}
/** Allowed range for thumb i: a range thumb stops at the other one (plus min-gap). */
function bounds(i) {
  if (!range.value) return [props.min, props.max]
  return i === 0 ? [props.min, vals.value[1] - props.minGap] : [vals.value[0] + props.minGap, props.max]
}
// The value last set here: model.value still reads the old prop until the parent re-renders, so `change` reports this.
let latest = null
function setAt(i, v) {
  const [lo, hi] = bounds(i)
  const nv = Math.min(hi, Math.max(lo, snap(v)))
  if (!range.value) { latest = nv; if (nv !== model.value) model.value = nv; return }
  const next = [...vals.value]
  next[i] = nv
  latest = next
  if (nv !== vals.value[i]) model.value = next
}

const track = ref(null)
const thumbs = []
const active = ref(-1) // thumb being dragged
const kbd = ref(-1) // thumb focused from the keyboard
const thumbLabel = (i) => (!range.value ? props.label : props.labels?.[i] || `${i ? 'Maximum' : 'Minimum'}${props.label ? ' ' + props.label.toLowerCase() : ''}`)
const showTip = (i) => props.tooltip === 'always' || (props.tooltip === 'auto' && (active.value === i || kbd.value === i))

// clientX and the track's rect are both in screen px, so the ratio is the same at any UI zoom (html { zoom }):
// no need to divide by currentZoom() as usePopover does for fixed positions.
function valueAt(e) {
  const r = track.value.getBoundingClientRect()
  return props.min + Math.min(1, Math.max(0, (e.clientX - r.left) / (r.width || 1))) * span.value
}
let endDrag = null
onBeforeUnmount(() => endDrag?.())
function startDrag(i, e) {
  active.value = i
  kbd.value = -1
  thumbs[i]?.focus({ preventScroll: true })
  const move = (ev) => {
    const v = valueAt(ev)
    // Thumbs sitting on the same value: drag whichever one can move in the pointer's direction.
    if (range.value && vals.value[0] === vals.value[1]) {
      const j = v < vals.value[0] ? 0 : v > vals.value[1] ? 1 : active.value
      if (j !== active.value) { active.value = j; thumbs[j]?.focus({ preventScroll: true }) }
    }
    setAt(active.value, v)
  }
  const up = () => {
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', up)
    window.removeEventListener('pointercancel', up)
    endDrag = null
    active.value = -1
    emit('change', latest ?? model.value)
  }
  endDrag = up
  window.addEventListener('pointermove', move)
  window.addEventListener('pointerup', up)
  window.addEventListener('pointercancel', up)
}
function onThumbDown(i, e) {
  if (props.disabled || e.button !== 0) return
  e.preventDefault()
  e.stopPropagation()
  latest = range.value ? [...vals.value] : vals.value[0]
  startDrag(i, e)
}
function onTrackDown(e) {
  if (props.disabled || e.button !== 0) return
  e.preventDefault()
  const v = valueAt(e)
  let i = 0
  if (range.value) {
    const [a, b] = vals.value
    const da = Math.abs(v - a), db = Math.abs(v - b)
    i = da < db ? 0 : da > db ? 1 : v < a ? 0 : 1
  }
  setAt(i, v)
  startDrag(i, e)
}
function onKey(i, e) {
  if (props.disabled) return
  const big = e.shiftKey ? 10 : 1
  const page = Math.max(1, Math.round(span.value / 10 / props.step)) * props.step
  const d = { ArrowRight: props.step * big, ArrowUp: props.step * big, ArrowLeft: -props.step * big, ArrowDown: -props.step * big, PageUp: page, PageDown: -page }[e.key]
  const v = d != null ? vals.value[i] + d : e.key === 'Home' ? props.min : e.key === 'End' ? props.max : null
  if (v == null) return
  e.preventDefault()
  kbd.value = i
  setAt(i, v)
  emit('change', latest)
}
function onFocus(i, e) { kbd.value = active.value < 0 && e.target.matches(':focus-visible') ? i : -1 }

const fill = computed(() => (range.value ? { left: pct(vals.value[0]) + '%', width: pct(vals.value[1]) - pct(vals.value[0]) + '%' } : { left: '0%', width: pct(vals.value[0]) + '%' }))
const inFill = (v) => (range.value ? v >= vals.value[0] && v <= vals.value[1] : v <= vals.value[0])
const markList = computed(() => props.marks.map((m) => (typeof m === 'object' ? { value: m.value, label: m.label ?? props.format(m.value) } : { value: m, label: props.format(m) })))
const tickList = computed(() => {
  const set = new Set(markList.value.map((m) => m.value))
  if (props.ticks && span.value / props.step <= 60) for (let v = props.min; v <= props.max + 1e-9; v += props.step) set.add(Number(v.toFixed(dec(props.step))))
  return [...set].filter((v) => v > props.min && v < props.max)
})
/** Labels at either end line up with the slider's edges instead of hanging over them. */
const edge = (p) => (p <= 0 ? '-translate-x-[9px]' : p >= 100 ? 'translate-x-[calc(-100%_+_9px)]' : '-translate-x-1/2')
const tipEdge = (p) => (p < 8 ? 'left-[-4px]' : p > 92 ? 'right-[-4px]' : 'left-1/2 -translate-x-1/2')
</script>
<template>
  <div :role="range ? 'group' : undefined" :aria-label="range ? label : undefined"
    :class="['relative min-w-0 select-none touch-none', tooltip === 'always' && 'pt-8', disabled && 'opacity-50']">
    <div ref="track" :class="['relative mx-[9px] flex h-[18px] items-center', disabled ? 'cursor-not-allowed' : 'cursor-pointer']" @pointerdown="onTrackDown">
      <div class="absolute inset-x-0 top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-line dark:bg-line-strong" />
      <div class="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-brand-500" :style="fill" />
      <span v-for="t in tickList" :key="'t' + t" :class="['absolute top-1/2 size-1 -translate-x-1/2 -translate-y-1/2 rounded-full', inFill(t) ? 'bg-on-brand/70' : 'bg-ink-4/60']" :style="{ left: pct(t) + '%' }" />
      <div v-for="(v, i) in vals" :key="i" :ref="(el) => (thumbs[i] = el)" role="slider" :tabindex="disabled ? -1 : 0"
        :aria-label="thumbLabel(i)" :aria-valuenow="v" :aria-valuemin="bounds(i)[0]" :aria-valuemax="bounds(i)[1]" :aria-valuetext="format(v)"
        aria-orientation="horizontal" :aria-disabled="disabled || undefined"
        :class="['group absolute top-0 size-[18px] -translate-x-1/2 rounded-full border-2 border-brand-500 bg-surface shadow-sm outline-none transition-shadow focus-visible:focus-ring',
          active === i ? 'z-20 cursor-grabbing ring-4 ring-brand-500/20' : 'z-10', !disabled && active < 0 && 'cursor-grab hover:ring-4 hover:ring-brand-500/15']"
        :style="{ left: pct(v) + '%' }"
        @pointerdown="onThumbDown(i, $event)" @keydown="onKey(i, $event)" @focus="onFocus(i, $event)" @blur="kbd === i && (kbd = -1)">
        <span v-if="tooltip !== 'never'" aria-hidden="true"
          :class="['pointer-events-none absolute bottom-full mb-2 whitespace-nowrap rounded-md bg-ink px-2 py-1 text-[12px] font-semibold leading-4 text-surface shadow-md transition-opacity num', tipEdge(pct(v)),
            showTip(i) ? 'opacity-100' : tooltip === 'auto' && !disabled ? 'opacity-0 group-hover:opacity-100' : 'opacity-0']">{{ format(v) }}</span>
      </div>
    </div>
    <div v-if="markList.length" class="relative mx-[9px] mt-2 h-4 text-[12px] leading-4">
      <span v-for="m in markList" :key="'m' + m.value" :class="['absolute top-0 whitespace-nowrap num', edge(pct(m.value)), inFill(m.value) ? 'text-ink-2' : 'text-ink-4']" :style="{ left: pct(m.value) + '%' }">{{ m.label }}</span>
    </div>
  </div>
</template>
