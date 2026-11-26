<script setup>
/**
 * Trend over time: one or more lines on a value axis, with a hover read-out and a legend.
 * <LineChart :labels="['Jul', 'Aug', 'Sep']" :series="[{ label: 'Quoted', data: [620, 710, 680] }, { label: 'Won', data: [210, 260, 240] }]" :format="moneyShort" />
 * series: [{ label, data: number[], tone?, dashed? }]. A null in data leaves a gap. Without tones, series take the order in lib/charts
 * (teal, violet, amber, blue, orange, gray); green and red are for series that mean good or bad. dashed: a forecast or last year.
 * labels: the x labels, one per point. Labels that do not fit are thinned out, keeping the latest.
 * area: soft fill under each line (best with one series). end-labels: prints each series' last value at the end of its line.
 * format: (n) => string for the read-out and end labels. tick-format: (n) => string for the value axis (compact numbers by default).
 * The axis starts at 0; from-zero="false" fits it to the data, and min / max fix it. target + target-label draw a reference line, named under the chart.
 * legend: shown for two or more series; click an item to hide that series. height: px, including the x axis.
 * Hover, or focus the chart and use the arrow keys, to read every series at one point. Screen readers get the same numbers as a table.
 */
import { computed, nextTick, ref, watch } from 'vue'
import ChartLegend from './ChartLegend.vue'
import { TIP, compact, niceTicks, seriesClass, seriesTone, textWidth, tipLeft, useWidth } from '@/lib/charts'
const props = defineProps({
  series: { type: Array, required: true },
  labels: { type: Array, default: () => [] },
  height: { type: Number, default: 240 },
  area: Boolean,
  endLabels: Boolean,
  format: Function,
  tickFormat: Function,
  max: Number,
  min: Number,
  fromZero: { type: Boolean, default: true },
  target: Number,
  targetLabel: { type: String, default: 'Target' },
  legend: { type: Boolean, default: true },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth()
const hidden = ref([])
const fmt = (n) => (n == null ? '-' : props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const tick = (n) => (props.tickFormat ? props.tickFormat(n) : compact(n))
const num = (v) => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v))

const all = computed(() => props.series.map((s, i) => {
  const tone = seriesTone(s, i)
  return { ...s, i, tone, cls: seriesClass(tone).text, bg: seriesClass(tone).bg, data: (s.data || []).map(num), off: hidden.value.includes(s.label) }
}))
const shown = computed(() => all.value.filter((s) => !s.off))
const n = computed(() => Math.max(props.labels.length, ...all.value.map((s) => s.data.length), 0))
const values = computed(() => shown.value.flatMap((s) => s.data).filter((v) => v != null))
const empty = computed(() => !n.value || !values.value.length)

const scale = computed(() => {
  const vals = props.target != null ? [...values.value, props.target] : values.value
  const hi = props.max ?? Math.max(...vals, 0)
  let lo = props.min ?? (props.fromZero ? Math.min(0, ...vals) : Math.min(...vals, hi))
  if (props.min == null && !props.fromZero && vals.length) { const { step } = niceTicks(hi, 4, lo); lo = Math.floor(lo / step) * step }
  const t = niceTicks(hi <= lo ? lo + 1 : hi, 4, lo)
  return { lo, hi: props.max ?? t.max, ticks: props.max != null ? t.ticks.filter((v) => v <= props.max) : t.ticks }
})

const PAD_T = 12, PAD_B = 26
const ends = computed(() => (props.endLabels ? shown.value.map((s) => { const i = s.data.findLastIndex((v) => v != null); return i < 0 ? null : { s, i, v: s.data[i], text: fmt(s.data[i]) } }).filter(Boolean) : []))
const padL = computed(() => Math.max(28, Math.max(...scale.value.ticks.map((t) => textWidth(tick(t))), 0) + 12))
const padR = computed(() => Math.max(14, textWidth(props.labels[n.value - 1]) / 2 + 4, ends.value.length ? Math.max(...ends.value.map((e) => textWidth(e.text, 6.8))) + 16 : 0))
const plotW = computed(() => Math.max(40, W.value - padL.value - padR.value))
const plotH = computed(() => Math.max(40, props.height - PAD_T - PAD_B))
const x = (i) => padL.value + (n.value <= 1 ? plotW.value / 2 : (i / (n.value - 1)) * plotW.value)
const y = (v) => { const { lo, hi } = scale.value; return PAD_T + (1 - (v - lo) / (hi - lo || 1)) * plotH.value }
const base = computed(() => PAD_T + plotH.value)

/** Runs of consecutive points (a null breaks the line). */
const runs = (s) => { const out = []; let cur = []; s.data.forEach((v, i) => { if (v == null) { if (cur.length) out.push(cur); cur = [] } else cur.push({ i, v }) }); if (cur.length) out.push(cur); return out }
const lines = computed(() => shown.value.map((s) => {
  const rs = runs(s)
  const d = rs.map((r) => r.map((p, k) => `${k ? 'L' : 'M'}${x(p.i).toFixed(1)} ${y(p.v).toFixed(1)}`).join('')).join('')
  const fill = rs.filter((r) => r.length > 1).map((r) => `${r.map((p, k) => `${k ? 'L' : 'M'}${x(p.i).toFixed(1)} ${y(p.v).toFixed(1)}`).join('')}L${x(r[r.length - 1].i).toFixed(1)} ${base.value}L${x(r[0].i).toFixed(1)} ${base.value}Z`).join('')
  const lastI = s.data.findLastIndex((v) => v != null)
  return { s, d, fill, last: lastI < 0 ? null : { x: x(lastI), y: y(s.data[lastI]) }, lone: rs.filter((r) => r.length === 1).map((r) => r[0]) }
}))
/** End labels that would sit on top of each other are dropped: the legend and read-out carry those. */
const endLabelsShown = computed(() => {
  const placed = []
  for (const e of ends.value) { const ey = y(e.v); if (placed.every((p) => Math.abs(p.y - ey) >= 14)) placed.push({ ...e, x: x(e.i) + 9, y: ey }) }
  return placed
})
const xLabels = computed(() => {
  if (!n.value) return []
  const gap = n.value > 1 ? plotW.value / (n.value - 1) : plotW.value
  const need = Math.max(...props.labels.map((l) => textWidth(l)), 12) + 14
  const every = Math.max(1, Math.ceil(need / gap))
  return props.labels.map((l, i) => ({ l, i })).filter(({ i }) => (n.value - 1 - i) % every === 0)
    .map(({ l, i }) => ({ l, x: x(i) }))
})

/* ---- hover and keyboard read-out ---- */
const active = ref(null)
const tip = ref(null)
const tipW = ref(150)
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
const aria = computed(() => props.label || (empty.value ? props.emptyText : `Line chart of ${shown.value.map((s) => s.label).join(', ')} over ${n.value} points. Use the arrow keys to read values.`))
</script>
<template>
  <div class="w-full min-w-0">
    <!-- The svg is taken out of the flow so its own width never props the container open: the chart always follows its parent. -->
    <div ref="el" class="relative rounded-md outline-none focus-visible:focus-ring" :style="{ height: height + 'px' }" :tabindex="empty ? undefined : 0" role="group" :aria-label="aria"
      @keydown="onKey" @blur="active = null">
      <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" class="absolute left-0 top-0 block touch-pan-y select-none" aria-hidden="true" @pointermove="onMove" @pointerdown="onMove" @pointerleave="active = null">
        <!-- value axis -->
        <g v-for="t in (empty ? scale.ticks.slice(0, 1) : scale.ticks)" :key="t">
          <line :x1="padL" :x2="W - padR" :y1="y(t)" :y2="y(t)" :class="t === scale.lo ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
          <text :x="padL - 8" :y="y(t)" dy="0.32em" text-anchor="end" class="num fill-ink-4 text-[11px]">{{ tick(t) }}</text>
        </g>
        <text v-for="l in xLabels" :key="l.x" :x="l.x" :y="height - 8" text-anchor="middle" class="fill-ink-3 text-[11.5px]">{{ l.l }}</text>
        <template v-if="!empty">
          <!-- reference line -->
          <g v-if="target != null">
            <line :x1="padL" :x2="W - padR" :y1="y(target)" :y2="y(target)" class="stroke-ink-3" stroke-width="1.25" stroke-dasharray="5 4" />
          </g>
          <line v-if="active != null" :x1="x(active)" :x2="x(active)" :y1="PAD_T" :y2="base" class="stroke-line-strong" stroke-width="1" />
          <g v-for="l in lines" :key="l.s.label" :class="l.s.cls">
            <path v-if="area && l.fill" :d="l.fill" fill="currentColor" fill-opacity="0.1" />
            <path :d="l.d" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" :stroke-dasharray="l.s.dashed ? '5 5' : undefined" />
            <circle v-for="p in l.lone" :key="p.i" :cx="x(p.i)" :cy="y(p.v)" r="3" fill="currentColor" />
            <circle v-if="l.last && active == null" :cx="l.last.x" :cy="l.last.y" r="4" fill="currentColor" class="stroke-surface" stroke-width="2" />
            <circle v-if="active != null && l.s.data[active] != null" :cx="x(active)" :cy="y(l.s.data[active])" r="4.5" fill="currentColor" class="stroke-surface" stroke-width="2" />
          </g>
          <text v-for="e in endLabelsShown" :key="e.s.label" :x="e.x" :y="e.y" dy="0.32em" class="num fill-ink text-[11.5px] font-semibold">{{ e.text }}</text>
        </template>
        <text v-else :x="padL + plotW / 2" :y="PAD_T + plotH / 2" text-anchor="middle" class="fill-ink-4 text-[12.5px]">{{ emptyText }}</text>
      </svg>
      <div v-if="active != null && !empty" ref="tip" :class="TIP" :style="tipStyle">
        <div v-if="labels[active] != null" class="mb-1 font-semibold text-ink">{{ labels[active] }}</div>
        <div v-for="s in shown" :key="s.label" class="flex items-center gap-2 py-px">
          <i :class="['h-0.5 w-3 shrink-0 rounded-full', s.bg]" />
          <span class="min-w-0 flex-1 truncate text-ink-3">{{ s.label }}</span>
          <b class="num font-semibold text-ink">{{ fmt(s.data[active]) }}</b>
        </div>
      </div>
    </div>
    <div v-if="(legend && all.length > 1) || (target != null && !empty)" class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5" :style="{ paddingLeft: padL - 4 + 'px' }">
      <ChartLegend v-if="legend && all.length > 1" v-model:hidden="hidden" :items="all" kind="line" toggle />
      <span v-if="target != null" class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><i class="w-3.5 border-t-[1.5px] border-dashed border-ink-3" />{{ targetLabel }}<b class="num font-semibold text-ink">{{ fmt(target) }}</b></span>
    </div>
    <table class="sr-only">
      <caption>{{ label || 'Chart data' }}</caption>
      <thead><tr><th scope="col">Period</th><th v-for="s in all" :key="s.label" scope="col">{{ s.label }}</th></tr></thead>
      <tbody><tr v-for="i in n" :key="i"><th scope="row">{{ labels[i - 1] ?? i }}</th><td v-for="s in all" :key="s.label">{{ fmt(s.data[i - 1]) }}</td></tr></tbody>
    </table>
  </div>
</template>
