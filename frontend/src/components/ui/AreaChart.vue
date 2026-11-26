<script setup>
/**
 * How a total and its mix change over time: filled bands stacked on a value axis, with a hover read-out and a legend.
 * <AreaChart :labels="['Jul', 'Aug', 'Sep']" :series="[{ label: 'Expo', data: [420, 510, 480] }, { label: 'M & E', data: [180, 240, 210] }]" :format="moneyShort" />
 * series: [{ label, data: number[], tone? }] and labels: the same shape as LineChart and ColumnChart, so the three swap freely.
 * Without tones, series take the order in lib/charts (teal, violet, amber, blue, orange, gray).
 * Stacked by default: the first series sits on the axis and each next one on top, so the upper edge is the total. Every band has a 2px
 * top line and a soft fill of the same colour. :stacked="false" lays the series over each other from the axis instead (two series at most).
 * percent: each point is shown as shares of 100%, for when the mix matters more than the size. One series draws a plain filled line.
 * format: (n) => string for the read-out. tick-format: (n) => string for the value axis (compact numbers by default). max: fixes the top of the axis.
 * legend: shown for two or more series; click an item to hide that series and the stack closes up. height: px, including the x axis.
 * A missing or negative value counts as 0, because a stack needs a number at every point; to show a gap, use LineChart.
 * Hover, or focus the chart and use the arrow keys, to read every series and the total at one point. Screen readers get the same numbers as a table.
 */
import { computed, nextTick, ref, watch } from 'vue'
import ChartLegend from './ChartLegend.vue'
import { TIP, compact, niceTicks, seriesClass, seriesTone, textWidth, tipLeft, useWidth } from '@/lib/charts'
const props = defineProps({
  series: { type: Array, required: true },
  labels: { type: Array, default: () => [] },
  height: { type: Number, default: 240 },
  stacked: { type: Boolean, default: true },
  percent: Boolean,
  format: Function,
  tickFormat: Function,
  max: Number,
  legend: { type: Boolean, default: true },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth()
const hidden = ref([])
const fmt = (v) => (v == null ? '-' : props.format ? props.format(v) : Number(v).toLocaleString('en-AU'))
const tick = (v) => (props.percent ? v + '%' : props.tickFormat ? props.tickFormat(v) : compact(v))
const pct = (v) => (v > 0 && v < 0.5 ? '<1%' : Math.round(v) + '%')
const num = (v) => (v == null || v === '' || !Number.isFinite(Number(v)) ? null : Number(v))
const pos = (v) => Math.max(0, v || 0)

const all = computed(() => props.series.map((s, i) => {
  const tone = seriesTone(s, i)
  return { ...s, i, tone, cls: seriesClass(tone).text, bg: seriesClass(tone).bg, data: (s.data || []).map(num), off: hidden.value.includes(s.label) }
}))
const shown = computed(() => all.value.filter((s) => !s.off))
const n = computed(() => Math.max(props.labels.length, ...all.value.map((s) => s.data.length), 0))
const stack = computed(() => props.stacked || props.percent)
const totals = computed(() => Array.from({ length: n.value }, (_, i) => shown.value.reduce((t, s) => t + pos(s.data[i]), 0)))
const empty = computed(() => !n.value || !shown.value.some((s) => s.data.some((v) => v > 0)))
/** A series' value at point i in axis units: the value itself, or its share of that point's total. */
const share = (s, i) => (totals.value[i] ? (pos(s.data[i]) / totals.value[i]) * 100 : 0)
const unit = (s, i) => (props.percent ? share(s, i) : pos(s.data[i]))
/** Each visible series with the bottom and top of its band at every point. */
const bands = computed(() => {
  const floor = Array(n.value).fill(0)
  return shown.value.map((s) => {
    const lo = [], hi = []
    for (let i = 0; i < n.value; i++) {
      const v = unit(s, i)
      lo.push(stack.value ? floor[i] : 0)
      hi.push(stack.value ? (floor[i] += v) : v)
    }
    return { s, lo, hi }
  })
})
const scale = computed(() => {
  if (props.percent) return { hi: 100, ticks: [0, 25, 50, 75, 100] }
  const peak = stack.value ? Math.max(...totals.value, 0) : Math.max(...shown.value.flatMap((s) => s.data.map(pos)), 0)
  const t = niceTicks(props.max ?? peak, 4)
  return { hi: props.max ?? t.max, ticks: props.max != null ? t.ticks.filter((v) => v <= props.max) : t.ticks }
})

const PAD_T = 12, PAD_B = 26, GAP = 2.5
const padL = computed(() => Math.max(28, Math.max(...scale.value.ticks.map((t) => textWidth(tick(t))), 0) + 12))
const padR = computed(() => Math.max(14, textWidth(props.labels[n.value - 1]) / 2 + 4))
const plotW = computed(() => Math.max(40, W.value - padL.value - padR.value))
const plotH = computed(() => Math.max(40, props.height - PAD_T - PAD_B))
const base = computed(() => PAD_T + plotH.value)
const x = (i) => padL.value + (n.value <= 1 ? plotW.value / 2 : (i / (n.value - 1)) * plotW.value)
const y = (v) => PAD_T + (1 - Math.min(v, scale.value.hi) / (scale.value.hi || 1)) * plotH.value
/** The points a path runs through. One period has no width of its own, so it is drawn as a level band across the plot. */
const knots = computed(() => (n.value === 1 ? [{ i: 0, x: padL.value }, { i: 0, x: padL.value + plotW.value }] : Array.from({ length: n.value }, (_, i) => ({ i, x: x(i) }))))
const f = (v) => v.toFixed(1)
const shapes = computed(() => bands.value.map((b, k) => {
  const ks = knots.value
  const top = ks.map((p) => ({ x: p.x, y: y(b.hi[p.i]) }))
  // A band above another starts a hair higher, which leaves a thin strip of surface over the line below it.
  const bottom = ks.map((p, j) => ({ x: p.x, y: stack.value && k > 0 ? Math.max(top[j].y, y(b.lo[p.i]) - GAP) : base.value }))
  const line = top.map((p, j) => `${j ? 'L' : 'M'}${f(p.x)} ${f(p.y)}`).join('')
  const fill = `${line}${bottom.slice().reverse().map((p) => `L${f(p.x)} ${f(p.y)}`).join('')}Z`
  return { s: b.s, line, fill, hi: b.hi }
}))
/** Lines are painted from the top band down, so a band that is 0 at some point never hides the line of the one beneath it. */
const lines = computed(() => shapes.value.slice().reverse())
const xLabels = computed(() => {
  if (!n.value) return []
  const gap = n.value > 1 ? plotW.value / (n.value - 1) : plotW.value
  const need = Math.max(...props.labels.map((l) => textWidth(l)), 12) + 14
  const every = Math.max(1, Math.ceil(need / gap))
  return props.labels.map((l, i) => ({ l, i })).filter(({ i }) => (n.value - 1 - i) % every === 0).map(({ l, i }) => ({ l, x: x(i) }))
})

/* ---- hover and keyboard read-out ---- */
const active = ref(null)
const tip = ref(null)
const tipW = ref(160)
function onMove(e) {
  if (empty.value) return
  const r = e.currentTarget.getBoundingClientRect()
  const px = ((e.clientX - r.left) / r.width) * W.value // the rect and the pointer share the page zoom, so the ratio is safe
  const i = n.value <= 1 ? 0 : Math.round(((px - padL.value) / plotW.value) * (n.value - 1))
  active.value = Math.max(0, Math.min(n.value - 1, i))
}
function onKey(e) {
  if (empty.value) return
  const cur = active.value ?? n.value - 1
  const go = { ArrowLeft: cur - 1, ArrowRight: active.value == null ? cur : cur + 1, Home: 0, End: n.value - 1 }[e.key]
  if (go != null) { e.preventDefault(); active.value = Math.max(0, Math.min(n.value - 1, go)) }
  else if (e.key === 'Escape') active.value = null
}
watch(active, () => nextTick(() => { if (tip.value) tipW.value = tip.value.offsetWidth }), { flush: 'post' })
watch(n, () => { active.value = null })
const tipStyle = computed(() => (active.value == null ? {} : { left: tipLeft(x(active.value), tipW.value, W.value) + 'px', top: PAD_T + 'px' }))
/** Markers on the active point: one per band that has a value there. */
const marks = computed(() => (active.value == null ? [] : shapes.value.filter((b) => pos(b.s.data[active.value]) > 0).map((b) => ({ key: b.s.label, cls: b.s.cls, y: y(b.hi[active.value]) }))))
const showTotal = computed(() => stack.value && shown.value.length > 1)
const cell = (s, i) => (props.percent ? `${fmt(s.data[i])} (${pct(share(s, i))})` : fmt(s.data[i]))
const aria = computed(() => props.label || (empty.value ? props.emptyText : `${stack.value && shown.value.length > 1 ? 'Stacked area' : 'Area'} chart of ${shown.value.map((s) => s.label).join(', ')} over ${n.value} ${n.value === 1 ? 'point' : 'points'}. Use the arrow keys to read values.`))
</script>
<template>
  <div class="relative w-full min-w-0">
    <!-- The svg is taken out of the flow so its own width never props the container open: the chart always follows its parent. -->
    <div ref="el" class="relative rounded-md outline-none focus-visible:focus-ring" :style="{ height: height + 'px' }" :tabindex="empty ? undefined : 0" role="group" :aria-label="aria"
      @keydown="onKey" @blur="active = null">
      <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" class="absolute left-0 top-0 block touch-pan-y select-none" aria-hidden="true" @pointermove="onMove" @pointerdown="onMove" @pointerleave="active = null">
        <!-- value axis -->
        <g v-for="t in (empty ? scale.ticks.slice(0, 1) : scale.ticks)" :key="t">
          <line :x1="padL" :x2="W - padR" :y1="y(t)" :y2="y(t)" :class="t === 0 ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
          <text :x="padL - 8" :y="y(t)" dy="0.32em" text-anchor="end" class="num fill-ink-4 text-[11px]">{{ tick(t) }}</text>
        </g>
        <text v-for="l in xLabels" :key="l.x" :x="l.x" :y="height - 8" text-anchor="middle" class="fill-ink-3 text-[11.5px]">{{ l.l }}</text>
        <template v-if="!empty">
          <path v-for="b in shapes" :key="'f' + b.s.label" data-band :d="b.fill" fill="currentColor" :fill-opacity="stack ? 0.24 : 0.12" :class="b.s.cls" />
          <line v-if="active != null" :x1="x(active)" :x2="x(active)" :y1="PAD_T" :y2="base" class="stroke-ink-4" stroke-width="1" />
          <path v-for="b in lines" :key="'l' + b.s.label" :d="b.line" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" :class="b.s.cls" />
          <circle v-for="m in marks" :key="m.key" data-mark :cx="x(active)" :cy="m.y" r="5" fill="currentColor" stroke-width="2" :class="[m.cls, 'stroke-surface']" />
        </template>
        <text v-else :x="padL + plotW / 2" :y="PAD_T + plotH / 2" text-anchor="middle" class="fill-ink-4 text-[12.5px]">{{ emptyText }}</text>
      </svg>
      <div v-if="active != null && !empty" ref="tip" data-tip :class="TIP" :style="tipStyle">
        <div v-if="labels[active] != null" class="mb-1 font-semibold text-ink">{{ labels[active] }}</div>
        <div v-for="s in shown" :key="s.label" class="flex items-center gap-2 py-px">
          <i :class="['size-2 shrink-0 rounded-[2px]', s.bg]" />
          <span class="min-w-0 flex-1 truncate text-ink-3">{{ s.label }}</span>
          <span v-if="percent" class="num text-ink-3">{{ fmt(s.data[active]) }}</span>
          <b :class="['num font-semibold text-ink', percent && 'min-w-8 text-right']">{{ percent ? pct(share(s, active)) : fmt(s.data[active]) }}</b>
        </div>
        <div v-if="showTotal" class="mt-1 flex items-center gap-2 border-t border-line pt-1">
          <span class="flex-1 text-ink-3">Total</span><b class="num font-semibold text-ink">{{ fmt(totals[active]) }}</b>
        </div>
      </div>
    </div>
    <div v-if="legend && all.length > 1" class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5" :style="{ paddingLeft: padL - 4 + 'px' }">
      <ChartLegend v-model:hidden="hidden" :items="all" toggle />
    </div>
    <table class="sr-only">
      <caption>{{ label || 'Chart data' }}{{ percent ? ', with each share of the total' : '' }}</caption>
      <thead><tr><th scope="col">Period</th><th v-for="s in all" :key="s.label" scope="col">{{ s.label }}</th><th v-if="showTotal" scope="col">Total</th></tr></thead>
      <tbody><tr v-for="i in n" :key="i"><th scope="row">{{ labels[i - 1] ?? i }}</th><td v-for="s in all" :key="s.label">{{ s.off ? fmt(s.data[i - 1]) : cell(s, i - 1) }}</td><td v-if="showTotal">{{ fmt(totals[i - 1]) }}</td></tr></tbody>
    </table>
  </div>
</template>
