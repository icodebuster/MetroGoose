<script setup>
/**
 * The spread of one measure: how many items fall in each range. Days from enquiry to quote, margin across quotes.
 * <Histogram :values="[1.5, 2.2, 3.4, 3.8, 4.1, 6.5]" x-unit="days" unit="quotes" unit-one="quote" mark="median" />
 * values: number[], one per item (anything that is not a number is skipped). The ranges ("bins") get a clean width chosen from the data:
 * 1, 2, 2.5 or 5 times a power of ten. bins: asks for that many equal ranges from the smallest value to the largest instead.
 * bin-width: fixes the width of a range. A range holds values from its lower edge up to, but not including, its upper edge; the last one includes both.
 * discrete: for whole numbers (crew size, revisions per quote): every value gets a bar of its own, labelled under the bar, and the read-out
 * says "4 people: 10 jobs (36%)" instead of a range. x-unit-one is the form of x-unit for exactly 1.
 * x-format: (n) => string for the edges on the axis and in the read-out. x-unit: a word after a range, "3 to 4 days". x-label: the axis title.
 * unit: what is being counted, "quotes"; unit-one is the form for exactly 1. The read-out says "3 to 4 days: 12 quotes (18%)".
 * mark: 'mean' | 'median' | a number draws a dashed reference line, named under the chart with its value (Average, Median or Target;
 * mark-label renames it). A number outside the data widens the axis to include it.
 * tone: a series colour from lib/charts (teal by default). height: px, including the axis labels.
 * Hover, or focus the chart and use the arrow keys, to read each range. Screen readers get the same numbers as a table.
 * For totals per named period use ColumnChart: a histogram's x axis is a number line, so its bars touch.
 */
import { computed, nextTick, ref, watch } from 'vue'
import { TIP, barPath, seriesClass, textWidth, tipLeft, useWidth } from '@/lib/charts'
const props = defineProps({
  values: { type: Array, required: true },
  bins: Number,
  binWidth: Number,
  discrete: Boolean,
  xFormat: Function,
  xUnit: { type: String, default: '' },
  xUnitOne: { type: String, default: '' },
  xLabel: { type: String, default: '' },
  unit: { type: String, default: '' },
  unitOne: { type: String, default: '' },
  mark: [String, Number],
  markLabel: { type: String, default: '' },
  tone: { type: String, default: 'teal' },
  height: { type: Number, default: 220 },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth()
const fx = (v) => (props.xFormat ? props.xFormat(v) : Number(v).toLocaleString('en-AU'))
const count = (n) => Number(n).toLocaleString('en-AU')
const clean = (v) => Math.round(v * 1e6) / 1e6
const vals = computed(() => (props.values || []).map((v) => (v == null || v === '' ? NaN : Number(v))).filter(Number.isFinite))
const total = computed(() => vals.value.length)

/* ---- the reference mark ---- */
const markAt = computed(() => {
  const v = vals.value, m = props.mark
  if (m == null || m === '' || !v.length) return null
  if (m === 'mean') return v.reduce((s, x) => s + x, 0) / v.length
  if (m === 'median') { const s = [...v].sort((a, b) => a - b), h = s.length >> 1; return s.length % 2 ? s[h] : (s[h - 1] + s[h]) / 2 }
  return Number.isFinite(Number(m)) ? Number(m) : null
})
const markFixed = computed(() => props.mark !== 'mean' && props.mark !== 'median' && markAt.value != null)
const markName = computed(() => props.markLabel || (props.mark === 'mean' ? 'Average' : props.mark === 'median' ? 'Median' : 'Target'))

/* ---- bins ---- */
const MAX_BINS = 60
/** 1, 2, 2.5 or 5 times a power of ten, and at least `raw`. */
const cleanStep = (raw) => { const mag = 10 ** Math.floor(Math.log10(raw)); return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw * (1 - 1e-9)) || 10 * mag }
const model = computed(() => {
  const v = vals.value
  if (!v.length) return null
  const ext = markFixed.value ? [markAt.value] : []
  const lo = Math.min(...v, ...ext), hi = Math.max(...v, ...ext)
  const whole = v.every(Number.isInteger)
  // discrete: one bar per whole number, when the values are whole and the run of them is short enough to draw.
  const single = props.discrete && whole && Math.floor(hi) - Math.floor(lo) < MAX_BINS
  let width, start, n
  if (single) {
    width = 1
    start = Math.floor(lo)
    n = Math.floor(hi) - start + 1
  } else if (props.bins > 0 && hi > lo) {
    n = Math.min(MAX_BINS, Math.max(1, Math.round(props.bins)))
    width = (hi - lo) / n
    start = lo
  } else {
    if (props.binWidth > 0) width = props.binWidth
    else if (hi === lo) width = Math.max(whole ? 1 : 0, cleanStep(Math.abs(lo) / 10 || 1)) // one value: a single range around it
    else {
      // Sturges' rule for how many ranges the data can carry, kept between 5 and 12.
      width = cleanStep((hi - lo) / Math.max(5, Math.min(12, Math.ceil(Math.log2(v.length) + 1))))
      if (whole && width < 1) width = 1
    }
    const size = () => {
      start = clean(Math.floor(lo / width + 1e-9) * width)
      const span = (hi - start) / width
      // Whole numbers in whole-number ranges: the largest value opens a range of its own, so no range holds an extra value.
      n = Math.max(1, whole && Number.isInteger(width) ? Math.floor(span + 1e-9) + 1 : Math.ceil(span - 1e-9))
    }
    size()
    if (n > MAX_BINS) { width = clean(width * Math.ceil(n / MAX_BINS)); size() }
  }
  const counts = Array(n).fill(0)
  for (const x of v) counts[Math.max(0, Math.min(n - 1, Math.floor((x - start) / width + 1e-9)))]++
  return { start, width, n, single, bins: counts.map((c, i) => ({ i, lo: clean(start + i * width), hi: clean(start + (i + 1) * width), n: c })) }
})
const empty = computed(() => !model.value)
const bins = computed(() => model.value?.bins || [])
/** A count axis in whole steps: 1, 2 or 5 times a power of ten. */
const scale = computed(() => {
  const peak = Math.max(1, ...bins.value.map((b) => b.n))
  const raw = peak / 4, mag = 10 ** Math.floor(Math.log10(raw))
  const step = Math.max(1, [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw - 1e-9))
  const hi = Math.max(step, Math.ceil(peak / step) * step)
  return { hi, ticks: Array.from({ length: Math.round(hi / step) + 1 }, (_, i) => i * step) }
})

const PAD_T = 14
const padB = computed(() => (props.xLabel ? 46 : 26))
const padL = computed(() => Math.max(28, Math.max(...scale.value.ticks.map((t) => textWidth(count(t))), 0) + 12))
const padR = computed(() => Math.max(12, bins.value.length ? textWidth(fx(bins.value[bins.value.length - 1].hi)) / 2 + 2 : 0))
const plotW = computed(() => Math.max(40, W.value - padL.value - padR.value))
const plotH = computed(() => Math.max(40, props.height - PAD_T - padB.value))
const base = computed(() => PAD_T + plotH.value)
/** One or two ranges would make slabs across the whole plot, so a range is 120px wide at most and the group is centred. */
const band = computed(() => Math.min(120, plotW.value / Math.max(1, bins.value.length)))
const x0 = computed(() => padL.value + (plotW.value - band.value * bins.value.length) / 2)
const h = (v) => (v / scale.value.hi) * plotH.value
const bars = computed(() => bins.value.filter((b) => b.n > 0).map((b) => { const hh = Math.max(2, h(b.n)); return { i: b.i, d: barPath(x0.value + b.i * band.value + 1, base.value - hh, Math.max(1, band.value - 2), hh, 3) } }))
const xLabels = computed(() => {
  if (!bins.value.length) return []
  // Edges between the bars; or, for discrete values, each value under the middle of its own bar.
  const one = model.value.single
  const edges = one ? bins.value.map((b) => b.lo) : [...bins.value.map((b) => b.lo), bins.value[bins.value.length - 1].hi]
  const every = Math.max(1, Math.ceil((Math.max(...edges.map((e) => textWidth(fx(e)))) + 10) / band.value))
  return edges.map((e, i) => ({ i, x: x0.value + (i + (one ? 0.5 : 0)) * band.value, text: fx(e) })).filter((l) => l.i % every === 0)
})
const markX = computed(() => (model.value && markAt.value != null ? x0.value + ((markAt.value - model.value.start) / model.value.width + (model.value.single ? 0.5 : 0)) * band.value : null))
const markOn = computed(() => markX.value != null && markX.value >= x0.value - 0.5 && markX.value <= x0.value + band.value * bins.value.length + 0.5)
/** The mark's value, rounded one place finer than the ranges so an average does not print six decimals. */
const markText = computed(() => {
  if (!model.value || markAt.value == null) return ''
  const k = 10 ** Math.max(0, Math.min(6, 1 - Math.floor(Math.log10(model.value.width))))
  const v = markFixed.value ? markAt.value : Math.round(markAt.value * k) / k
  return fx(v) + xWord(v)
})

/* ---- hover and keyboard read-out ---- */
const xWord = (v) => { const w = v === 1 && props.xUnitOne ? props.xUnitOne : props.xUnit; return w ? ' ' + w : '' }
const range = (b) => (model.value?.single ? `${fx(b.lo)}${xWord(b.lo)}` : `${fx(b.lo)} to ${fx(b.hi)}${xWord()}`)
const amount = (n) => (props.unit ? `${count(n)} ${n === 1 && props.unitOne ? props.unitOne : props.unit}` : count(n))
const share = (b) => (total.value ? Math.round((b.n / total.value) * 100) : 0)
const sentence = (b) => `${range(b)}: ${amount(b.n)} (${share(b)}%)`
const active = ref(null)
const tip = ref(null)
const tipW = ref(180)
const act = computed(() => (active.value == null ? null : bins.value[active.value] || null))
const clamp = (i) => Math.max(0, Math.min(bins.value.length - 1, i))
function onMove(e) {
  if (empty.value) return
  const r = e.currentTarget.getBoundingClientRect()
  const px = ((e.clientX - r.left) / r.width) * W.value // the rect and the pointer share the page zoom, so the ratio is safe
  active.value = clamp(Math.floor((px - x0.value) / band.value))
}
function onKey(e) {
  if (empty.value) return
  const end = bins.value.length - 1, cur = active.value
  const go = { ArrowLeft: cur == null ? end : cur - 1, ArrowRight: cur == null ? 0 : cur + 1, Home: 0, End: end }[e.key]
  if (go != null) { e.preventDefault(); active.value = clamp(go) }
  else if (e.key === 'Escape') active.value = null
}
watch(active, () => nextTick(() => { if (tip.value) tipW.value = tip.value.offsetWidth }), { flush: 'post' })
watch(() => bins.value.length, () => { active.value = null })
const tipStyle = computed(() => (act.value ? { left: tipLeft(x0.value + (act.value.i + 0.5) * band.value, tipW.value, W.value, band.value / 2 + 6) + 'px', top: PAD_T + 'px' } : {}))
const title = computed(() => props.label || props.xLabel || 'Distribution')
const aria = computed(() => (empty.value ? `${title.value}: ${props.emptyText}` : `${title.value}: histogram of ${amount(total.value)} in ${bins.value.length} ${bins.value.length === 1 ? 'range' : 'ranges'}. Use the arrow keys to read each range.`))
</script>
<template>
  <div class="relative w-full min-w-0">
    <!-- The svg is taken out of the flow so its own width never props the container open: the chart always follows its parent. -->
    <div ref="el" class="relative rounded-md outline-none focus-visible:focus-ring" :style="{ height: height + 'px' }" :tabindex="empty ? undefined : 0" role="group" :aria-label="aria"
      @keydown="onKey" @blur="active = null">
      <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" class="absolute left-0 top-0 block touch-pan-y select-none" aria-hidden="true" @pointermove="onMove" @pointerdown="onMove" @pointerleave="active = null">
        <rect v-if="act" :x="x0 + band * act.i" :y="PAD_T" :width="band" :height="plotH" rx="4" class="fill-surface-3" />
        <!-- count axis -->
        <g v-for="t in (empty ? scale.ticks.slice(0, 1) : scale.ticks)" :key="t">
          <line :x1="padL" :x2="W - padR" :y1="base - h(t)" :y2="base - h(t)" :class="t === 0 ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
          <text v-if="!empty" :x="padL - 8" :y="base - h(t)" dy="0.32em" text-anchor="end" class="num fill-ink-4 text-[11px]">{{ count(t) }}</text>
        </g>
        <text v-if="xLabel" :x="padL + plotW / 2" :y="height - 6" text-anchor="middle" class="fill-ink-3 text-[11.5px] font-medium">{{ xLabel }}</text>
        <template v-if="!empty">
          <!-- bin edges -->
          <text v-for="l in xLabels" :key="l.i" :x="l.x" :y="base + 17" text-anchor="middle" class="num fill-ink-3 text-[11px]">{{ l.text }}</text>
          <path v-for="b in bars" :key="b.i" data-bar :d="b.d" fill="currentColor" :class="[seriesClass(tone).text, 'transition-opacity duration-150 motion-reduce:transition-none', active != null && active !== b.i && 'opacity-40']" />
          <!-- reference mark: a surface strip under the dashes keeps it readable where it crosses a bar -->
          <g v-if="markOn" data-mark>
            <line :x1="markX" :x2="markX" :y1="PAD_T - 6" :y2="base" class="stroke-surface" stroke-width="3.5" />
            <line :x1="markX" :x2="markX" :y1="PAD_T - 6" :y2="base" class="stroke-ink-2" stroke-width="1.25" stroke-dasharray="5 4" />
          </g>
        </template>
        <text v-else :x="padL + plotW / 2" :y="PAD_T + plotH / 2" text-anchor="middle" class="fill-ink-4 text-[12.5px]">{{ emptyText }}</text>
      </svg>
      <div v-if="act" ref="tip" data-tip :class="[TIP, 'w-max']" :style="tipStyle"><span class="text-ink-3">{{ range(act) }}:</span> <b class="num font-semibold text-ink">{{ amount(act.n) }}</b> <span class="num text-ink-3">({{ share(act) }}%)</span></div>
      <p class="sr-only" aria-live="polite">{{ act ? sentence(act) : '' }}</p>
    </div>
    <div v-if="markOn" class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5" :style="{ paddingLeft: padL - 4 + 'px' }">
      <span class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><i class="w-3.5 border-t-[1.5px] border-dashed border-ink-2" />{{ markName }}<b class="num font-semibold text-ink">{{ markText }}</b></span>
    </div>
    <table class="sr-only">
      <caption>{{ title }}{{ markOn ? `. ${markName} ${markText}.` : '' }}</caption>
      <thead><tr><th scope="col">{{ model?.single ? (xLabel || 'Value') : 'Range' }}</th><th scope="col">{{ unit ? unit.charAt(0).toUpperCase() + unit.slice(1) : 'Count' }}</th><th scope="col">Share</th></tr></thead>
      <tbody><tr v-for="b in bins" :key="b.i"><th scope="row">{{ range(b) }}</th><td>{{ count(b.n) }}</td><td>{{ share(b) }}%</td></tr></tbody>
    </table>
  </div>
</template>
