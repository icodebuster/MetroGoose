<script setup>
/**
 * Tiny trend line for stat tiles and table cells. No axes: it shows shape, not exact values.
 * <Sparkline :data="[12, 18, 15, 22, 30, 28, 34]" tone="green" area />
 * data: number[]. tone: teal (default) | green | red | amber | blue | violet | orange | gray.
 * area: soft fill under the line. dot: marks the last point (default on). markers: hollow dots on the high and low points.
 * width / height in px (default 96 x 28); fluid stretches to the container width.
 * Hover shows the nearest value; labels (same length as data) and format: (n) => string make it readable, e.g. "Wk 12: $48K".
 */
import { computed, onBeforeUnmount, onMounted, ref, useId } from 'vue'
const props = defineProps({
  data: { type: Array, required: true },
  tone: { type: String, default: 'teal' },
  area: Boolean,
  dot: { type: Boolean, default: true },
  markers: Boolean,
  width: { type: Number, default: 96 },
  height: { type: Number, default: 28 },
  fluid: Boolean,
  labels: Array,
  format: Function,
  label: String,
})
const TONE = {
  teal: 'text-brand-500', green: 'text-emerald-500', red: 'text-red-500', amber: 'text-amber-500', blue: 'text-blue-500',
  violet: 'text-violet-500', orange: 'text-orange-500', gray: 'text-gray-400 dark:text-gray-500',
}
const gid = 'spark-' + useId()
const box = ref(null)
const measured = ref(0)
let ro = null
onMounted(() => {
  if (!props.fluid || !box.value || typeof ResizeObserver === 'undefined') return
  ro = new ResizeObserver(([e]) => { measured.value = Math.round(e.contentRect.width) })
  ro.observe(box.value)
})
onBeforeUnmount(() => ro?.disconnect())
const W = computed(() => (props.fluid ? measured.value || props.width : props.width))

const PAD = 5 // keeps the 8px end dot and its ring inside the box
const nums = computed(() => props.data.map((v) => Number(v) || 0))
const pts = computed(() => {
  const d = nums.value, n = d.length
  if (!n) return []
  const lo = Math.min(...d), hi = Math.max(...d), span = hi - lo
  const w = W.value - PAD * 2, h = props.height - PAD * 2
  return d.map((v, i) => ({ v, i, x: PAD + (n === 1 ? w / 2 : (i / (n - 1)) * w), y: PAD + (span ? (1 - (v - lo) / span) * h : h / 2) }))
})
const line = computed(() => pts.value.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' '))
const fill = computed(() => {
  const p = pts.value
  if (p.length < 2) return ''
  const base = props.height - 1
  return `${line.value} L${p[p.length - 1].x.toFixed(1)} ${base} L${p[0].x.toFixed(1)} ${base} Z`
})
const last = computed(() => pts.value[pts.value.length - 1])
const extremes = computed(() => {
  const p = pts.value
  if (p.length < 3) return []
  const hi = p.reduce((a, b) => (b.v > a.v ? b : a)), lo = p.reduce((a, b) => (b.v < a.v ? b : a))
  return hi.v === lo.v ? [] : [{ ...hi, k: 'High' }, { ...lo, k: 'Low' }].filter((m) => m.i !== p.length - 1 || !props.dot)
})
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const say = (i) => (props.labels?.[i] != null ? `${props.labels[i]}: ` : '') + fmt(nums.value[i])
const aria = computed(() => props.label || (nums.value.length ? `Trend from ${fmt(nums.value[0])} to ${fmt(nums.value[nums.value.length - 1])}` : 'No data'))

const hover = ref(null)
function onMove(e) {
  const p = pts.value
  if (!p.length) return
  const rect = e.currentTarget.getBoundingClientRect()
  const x = ((e.clientX - rect.left) / rect.width) * W.value // rect and the pointer share the same zoom, so the ratio is safe
  hover.value = p.reduce((a, b) => (Math.abs(b.x - x) < Math.abs(a.x - x) ? b : a))
}
</script>
<template>
  <span ref="box" :class="['relative align-middle', fluid ? 'block w-full' : 'inline-block', TONE[tone] || TONE.teal]" :style="{ height: height + 'px', width: fluid ? undefined : width + 'px' }">
    <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" role="img" :aria-label="aria" class="block overflow-visible" @pointermove="onMove" @pointerleave="hover = null">
      <defs v-if="area">
        <linearGradient :id="gid" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="currentColor" stop-opacity="0.22" />
          <stop offset="100%" stop-color="currentColor" stop-opacity="0.02" />
        </linearGradient>
      </defs>
      <path v-if="area && fill" :d="fill" :fill="`url(#${gid})`" />
      <path v-if="pts.length > 1" :d="line" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
      <line v-if="!pts.length" :x1="PAD" :x2="W - PAD" :y1="height / 2" :y2="height / 2" class="stroke-line" stroke-width="2" stroke-dasharray="3 3" />
      <template v-if="markers">
        <circle v-for="m in extremes" :key="m.k" :cx="m.x" :cy="m.y" r="3" class="fill-surface" stroke="currentColor" stroke-width="1.5"><title>{{ m.k }}: {{ say(m.i) }}</title></circle>
      </template>
      <circle v-if="dot && last && !hover" :cx="last.x" :cy="last.y" r="4" fill="currentColor" class="stroke-surface" stroke-width="2" />
      <template v-if="hover">
        <line :x1="hover.x" :x2="hover.x" :y1="0" :y2="height" class="stroke-line-strong" stroke-width="1" />
        <circle :cx="hover.x" :cy="hover.y" r="4" fill="currentColor" class="stroke-surface" stroke-width="2" />
      </template>
    </svg>
    <span v-if="hover" class="pointer-events-none absolute bottom-full z-10 mb-1.5 -translate-x-1/2 whitespace-nowrap rounded-md bg-ink px-1.5 py-0.5 text-[11.5px] font-medium leading-4 text-surface shadow-md"
      :style="{ left: Math.min(Math.max(hover.x, 24), W - 24) + 'px' }">{{ say(hover.i) }}</span>
  </span>
</template>
