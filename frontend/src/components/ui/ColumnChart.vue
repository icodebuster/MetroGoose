<script setup>
/**
 * Vertical bars on a labelled value axis: one series, several side by side, or stacked. Hover read-out and legend included.
 * <ColumnChart :labels="['Jul', 'Aug', 'Sep']" :series="[{ label: 'Expo', data: [420, 510, 480] }, { label: 'M & E', data: [180, 240, 210] }]" stacked :format="moneyShort" />
 * series: [{ label, data: number[], tone? }], the same shape as LineChart. Without tones, series take the order in lib/charts.
 * stacked: series sit on top of each other and the read-out adds a total; otherwise they stand side by side.
 * value-labels: prints the value (or the stack total) on each bar where it fits. Use it for a few bars, not for twelve months.
 * format: (n) => string for the read-out and value labels. tick-format: (n) => string for the axis (compact numbers by default).
 * max: fixes the top of the axis. target + target-label: a reference line, named under the chart. highlight: index of one bar to keep at full strength
 * while the others fade (the current month). legend: shown for two or more series. height: px, including the x axis.
 * Hover, or focus the chart and use the arrow keys, to read every series for one bar. Screen readers get the same numbers as a table.
 * For a quick bar strip without an axis use BarChart; for ranked names use HBarChart.
 */
import { computed, nextTick, ref, watch } from 'vue'
import ChartLegend from './ChartLegend.vue'
import { TIP, barPath, compact, niceTicks, seriesClass, seriesTone, textWidth, tipLeft, useWidth } from '@/lib/charts'
const props = defineProps({
  series: { type: Array, required: true },
  labels: { type: Array, default: () => [] },
  height: { type: Number, default: 240 },
  stacked: Boolean,
  valueLabels: Boolean,
  format: Function,
  tickFormat: Function,
  max: Number,
  target: Number,
  targetLabel: { type: String, default: 'Target' },
  highlight: Number,
  legend: { type: Boolean, default: true },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth()
const hidden = ref([])
const fmt = (v) => (v == null ? '-' : props.format ? props.format(v) : Number(v).toLocaleString('en-AU'))
const tick = (v) => (props.tickFormat ? props.tickFormat(v) : compact(v))
const pos = (v) => Math.max(0, Number(v) || 0)

const all = computed(() => props.series.map((s, i) => {
  const tone = seriesTone(s, i)
  return { ...s, i, tone, cls: seriesClass(tone).text, bg: seriesClass(tone).bg, data: (s.data || []).map((v) => (v == null ? null : pos(v))), off: hidden.value.includes(s.label) }
}))
const shown = computed(() => all.value.filter((s) => !s.off))
const n = computed(() => Math.max(props.labels.length, ...all.value.map((s) => s.data.length), 0))
const totals = computed(() => Array.from({ length: n.value }, (_, i) => shown.value.reduce((t, s) => t + (s.data[i] || 0), 0)))
const empty = computed(() => !n.value || !shown.value.some((s) => s.data.some((v) => v)))
const scale = computed(() => {
  const peak = props.stacked ? Math.max(...totals.value, 0) : Math.max(...shown.value.flatMap((s) => s.data.map((v) => v || 0)), 0)
  const t = niceTicks(props.max ?? Math.max(peak, props.target ?? 0), 4)
  return { hi: props.max ?? t.max, ticks: props.max != null ? t.ticks.filter((v) => v <= props.max) : t.ticks }
})

const PAD_T = 18, PAD_B = 26, PAD_R = 8, GAP = 2
const padL = computed(() => Math.max(28, Math.max(...scale.value.ticks.map((t) => textWidth(tick(t))), 0) + 12))
const plotW = computed(() => Math.max(40, W.value - padL.value - PAD_R))
const plotH = computed(() => Math.max(40, props.height - PAD_T - PAD_B))
const band = computed(() => plotW.value / Math.max(1, n.value))
const base = computed(() => PAD_T + plotH.value)
const h = (v) => (v / (scale.value.hi || 1)) * plotH.value
const cx = (i) => padL.value + band.value * (i + 0.5)
/** Bars are capped at 24px: the rest of the band is air. */
const barW = computed(() => {
  const k = props.stacked ? 1 : Math.max(1, shown.value.length)
  return Math.max(2, Math.min(24, (band.value * 0.72 - GAP * (k - 1)) / k))
})
const bars = computed(() => {
  const out = []
  const k = shown.value.length
  for (let i = 0; i < n.value; i++) {
    if (props.stacked) {
      let up = 0
      const live = shown.value.filter((s) => s.data[i] > 0)
      live.forEach((s, j) => {
        const full = h(s.data[i]), top = j === live.length - 1
        // A 2px surface gap separates stacked segments; only the top one has rounded corners.
        const hh = Math.max(1, full - (top ? 0 : GAP))
        const yy = base.value - up - full + (top ? 0 : GAP)
        out.push({ key: `${i}-${s.i}`, i, cls: s.cls, d: top ? barPath(cx(i) - barW.value / 2, yy, barW.value, hh) : `M${cx(i) - barW.value / 2} ${yy}h${barW.value}v${hh}h${-barW.value}Z` })
        up += full
      })
    } else {
      const groupW = barW.value * k + GAP * (k - 1)
      shown.value.forEach((s, j) => {
        const v = s.data[i]
        if (!v) return
        const hh = Math.max(1, h(v))
        out.push({ key: `${i}-${s.i}`, i, cls: s.cls, d: barPath(cx(i) - groupW / 2 + j * (barW.value + GAP), base.value - hh, barW.value, hh) })
      })
    }
  }
  return out
})
const caps = computed(() => {
  if (!props.valueLabels || empty.value || (!props.stacked && shown.value.length !== 1)) return []
  return totals.value.map((t, i) => ({ i, text: fmt(t), x: cx(i), y: base.value - h(t) - 5 })).filter((c) => totals.value[c.i] > 0 && textWidth(c.text, 6.6) <= band.value - 2)
})
const xLabels = computed(() => {
  const need = Math.max(...props.labels.map((l) => textWidth(l)), 12) + 8
  const every = Math.max(1, Math.ceil(need / band.value))
  return props.labels.map((l, i) => ({ l, i, x: cx(i) })).filter(({ i }) => (n.value - 1 - i) % every === 0)
})

/* ---- hover and keyboard read-out ---- */
const active = ref(null)
const tip = ref(null)
const tipW = ref(150)
function onMove(e) {
  if (empty.value) return
  const r = e.currentTarget.getBoundingClientRect()
  const px = ((e.clientX - r.left) / r.width) * W.value // the rect and the pointer share the page zoom, so the ratio is safe
  active.value = Math.max(0, Math.min(n.value - 1, Math.floor((px - padL.value) / band.value)))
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
const tipStyle = computed(() => (active.value == null ? {} : { left: tipLeft(cx(active.value), tipW.value, W.value, band.value / 2 + 6) + 'px', top: PAD_T + 'px' }))
const dim = (i) => (active.value != null ? active.value !== i : props.highlight != null && props.highlight !== i)
const aria = computed(() => props.label || (empty.value ? props.emptyText : `Column chart of ${shown.value.map((s) => s.label).join(', ')} over ${n.value} bars. Use the arrow keys to read values.`))
</script>
<template>
  <div class="w-full min-w-0">
    <!-- The svg is taken out of the flow so its own width never props the container open: the chart always follows its parent. -->
    <div ref="el" class="relative rounded-md outline-none focus-visible:focus-ring" :style="{ height: height + 'px' }" :tabindex="empty ? undefined : 0" role="group" :aria-label="aria"
      @keydown="onKey" @blur="active = null">
      <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" class="absolute left-0 top-0 block touch-pan-y select-none" aria-hidden="true" @pointermove="onMove" @pointerdown="onMove" @pointerleave="active = null">
        <rect v-if="active != null && !empty" :x="padL + band * active" :y="PAD_T" :width="band" :height="plotH" rx="4" class="fill-surface-3" />
        <g v-for="t in (empty ? scale.ticks.slice(0, 1) : scale.ticks)" :key="t">
          <line :x1="padL" :x2="W - PAD_R" :y1="base - h(t)" :y2="base - h(t)" :class="t === 0 ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
          <text :x="padL - 8" :y="base - h(t)" dy="0.32em" text-anchor="end" class="num fill-ink-4 text-[11px]">{{ tick(t) }}</text>
        </g>
        <text v-for="l in xLabels" :key="l.i" :x="l.x" :y="height - 8" text-anchor="middle" :class="['text-[11.5px]', highlight === l.i ? 'fill-ink font-semibold' : 'fill-ink-3']">{{ l.l }}</text>
        <template v-if="!empty">
          <path v-for="b in bars" :key="b.key" :d="b.d" fill="currentColor" :class="[b.cls, 'transition-opacity duration-150 motion-reduce:transition-none', dim(b.i) && 'opacity-40']" />
          <text v-for="c in caps" :key="c.i" :x="c.x" :y="c.y" text-anchor="middle" class="num fill-ink-2 text-[11px] font-semibold">{{ c.text }}</text>
          <g v-if="target != null">
            <line :x1="padL" :x2="W - PAD_R" :y1="base - h(target)" :y2="base - h(target)" class="stroke-ink-3" stroke-width="1.25" stroke-dasharray="5 4" />
          </g>
        </template>
        <text v-else :x="padL + plotW / 2" :y="PAD_T + plotH / 2" text-anchor="middle" class="fill-ink-4 text-[12.5px]">{{ emptyText }}</text>
      </svg>
      <div v-if="active != null && !empty" ref="tip" :class="TIP" :style="tipStyle">
        <div v-if="labels[active] != null" class="mb-1 font-semibold text-ink">{{ labels[active] }}</div>
        <div v-for="s in shown" :key="s.label" class="flex items-center gap-2 py-px">
          <i :class="['size-2 shrink-0 rounded-[2px]', s.bg]" />
          <span class="min-w-0 flex-1 truncate text-ink-3">{{ s.label }}</span>
          <b class="num font-semibold text-ink">{{ fmt(s.data[active]) }}</b>
        </div>
        <div v-if="stacked && shown.length > 1" class="mt-1 flex items-center gap-2 border-t border-line pt-1">
          <span class="flex-1 text-ink-3">Total</span><b class="num font-semibold text-ink">{{ fmt(totals[active]) }}</b>
        </div>
      </div>
    </div>
    <div v-if="(legend && all.length > 1) || (target != null && !empty)" class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5" :style="{ paddingLeft: padL - 4 + 'px' }">
      <ChartLegend v-if="legend && all.length > 1" v-model:hidden="hidden" :items="all" toggle />
      <span v-if="target != null" class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><i class="w-3.5 border-t-[1.5px] border-dashed border-ink-3" />{{ targetLabel }}<b class="num font-semibold text-ink">{{ fmt(target) }}</b></span>
    </div>
    <table class="sr-only">
      <caption>{{ label || 'Chart data' }}</caption>
      <thead><tr><th scope="col">Period</th><th v-for="s in all" :key="s.label" scope="col">{{ s.label }}</th></tr></thead>
      <tbody><tr v-for="i in n" :key="i"><th scope="row">{{ labels[i - 1] ?? i }}</th><td v-for="s in all" :key="s.label">{{ fmt(s.data[i - 1]) }}</td></tr></tbody>
    </table>
  </div>
</template>
