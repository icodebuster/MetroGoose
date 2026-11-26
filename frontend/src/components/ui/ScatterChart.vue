<script setup>
/**
 * Two measures per item, one dot each: margin against value for every quote, hours against cost for every job.
 * <ScatterChart :points="[{ x: 48200, y: 31.5, label: 'Q20057.01_01', series: 'Expo' }, { x: 126000, y: 24.8, label: 'Q20061.01_02', series: 'M & E' }]" x-label="Quote value" y-label="Margin" :x-format="moneyShort" :y-format="(v) => v + '%'" />
 * points: [{ x, y, label, series?, size? }]. series colours the dots. Any two dots can end up side by side, so only the first three series
 * (in order of first appearance) get a colour: teal, violet, amber. The rest fold into one gray "Other". tones: { Won: 'green', Lost: 'red' }
 * fixes the colour of a series by name; green and red only for good and bad.
 * size: a third measure that scales the dot from 8 to 24px by area. size-label and size-format name and format it in the read-out and key.
 * x-label / y-label: the axis titles. x-format / y-format: (n) => string for the read-out and the axis; x-tick-format / y-tick-format
 * format the axis alone (a short form such as $50K). Axes fit the data, rounded out to clean steps; x-min, x-max, y-min, y-max fix an end.
 * x-ref / y-ref: a dashed reference line (a target margin, an approval limit), named under the chart with x-ref-label / y-ref-label.
 * trend: a straight line of best fit through the visible dots. legend: shown for two or more series; click an item to hide that series
 * (the axes stay where they are, so the other dots do not move). height: px, including the axis labels.
 * Hover reads the nearest dot (the pointer only has to be within 24px of it). Or focus the chart and use the arrow keys: left and right step
 * along x, up and down along y. Screen readers get the same numbers as a table.
 */
import { computed, nextTick, ref, watch } from 'vue'
import ChartLegend from './ChartLegend.vue'
import { SERIES, TIP, compact, niceTicks, seriesClass, seriesTone, textWidth, tipLeft, useWidth } from '@/lib/charts'
const props = defineProps({
  points: { type: Array, required: true },
  xLabel: { type: String, default: '' },
  yLabel: { type: String, default: '' },
  xFormat: Function,
  yFormat: Function,
  xTickFormat: Function,
  yTickFormat: Function,
  xMin: Number,
  xMax: Number,
  yMin: Number,
  yMax: Number,
  xRef: Number,
  yRef: Number,
  xRefLabel: { type: String, default: 'Target' },
  yRefLabel: { type: String, default: 'Target' },
  trend: Boolean,
  trendLabel: { type: String, default: 'Trend' },
  tones: Object,
  sizeLabel: { type: String, default: '' },
  sizeFormat: Function,
  height: { type: Number, default: 300 },
  legend: { type: Boolean, default: true },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth()
const hidden = ref([])
const say = (f, n) => (n == null ? '-' : f ? f(n) : Number(n).toLocaleString('en-AU'))
const fx = (n) => say(props.xFormat, n)
const fy = (n) => say(props.yFormat, n)
const fs = (n) => say(props.sizeFormat, n)
const tx = (n) => (props.xTickFormat || props.xFormat || compact)(n)
const ty = (n) => (props.yTickFormat || props.yFormat || compact)(n)
const num = (v) => (v == null || v === '' || !Number.isFinite(Number(v)) ? null : Number(v))
const seriesOf = (p) => (p?.series == null || p.series === '' ? '' : String(p.series))

/* ---- series: three colours at most, the rest share gray ---- */
const COLOURS = 3, OTHER = 'Other'
const groups = computed(() => {
  const names = []
  let loose = false // a dot with no series, or one literally called "Other"
  for (const p of props.points) {
    if (!p) continue
    const s = seriesOf(p)
    if (!s || s === OTHER) loose = true
    else if (!names.includes(s)) names.push(s)
  }
  const make = (label, tone, own) => ({ label, tone, own, cls: seriesClass(tone).text, bg: seriesClass(tone).bg })
  if (!names.length) return [make('', SERIES[0], null)]
  const out = names.slice(0, COLOURS).map((label, i) => make(label, seriesTone({ tone: props.tones?.[label] }, i), [label]))
  const rest = names.slice(COLOURS)
  // One folded series keeps its own name; two or more become "Other".
  if (rest.length || loose) out.push(make(rest.length === 1 && !loose ? rest[0] : OTHER, 'gray', null))
  return out
})
const pts = computed(() => props.points.map((p, i) => {
  const x = num(p?.x), y = num(p?.y)
  if (x == null || y == null) return null
  const series = seriesOf(p)
  const g = groups.value.find((q) => q.own?.includes(series)) || groups.value[groups.value.length - 1]
  return { i, x, y, series, g, size: num(p.size), label: p.label == null || p.label === '' ? `Item ${i + 1}` : String(p.label) }
}).filter(Boolean))
const empty = computed(() => !pts.value.length)

/* ---- axes: fitted to every point (hidden series included, so the picture holds still) ---- */
const clean = (v) => Math.round(v * 1e6) / 1e6
function axis(vals, min, max, refAt, count) {
  const v = refAt != null ? [...vals, refAt] : vals
  if (!v.length) return { lo: 0, hi: 1, ticks: [0, 1] }
  let dlo = Math.min(...v), dhi = Math.max(...v)
  if (dlo === dhi) { const pad = Math.abs(dlo) * 0.1 || 1; dlo -= pad; dhi += pad } // one value: give it room either side
  let lo = min ?? dlo, hi = max ?? dhi
  if (hi <= lo) { if (max == null) hi = lo + 1; else lo = hi - 1 }
  if (min == null) {
    // Round the low end down to a tick, and again if that widened the step.
    const from = lo
    let step = niceTicks(hi, count, lo).step
    for (let k = 0; k < 4; k++) {
      lo = clean(Math.floor(from / step + 1e-9) * step)
      const next = niceTicks(hi, count, lo).step
      if (next === step) break
      step = next
    }
  }
  const t = niceTicks(hi, count, lo)
  return max != null ? { lo, hi: max, ticks: t.ticks.filter((x) => x <= max + 1e-9) } : { lo, hi: t.max, ticks: t.ticks }
}
const xs = computed(() => axis(pts.value.map((p) => p.x), props.xMin, props.xMax, props.xRef, Math.max(2, Math.min(6, Math.floor((W.value - 60) / 110)))))
const ys = computed(() => axis(pts.value.map((p) => p.y), props.yMin, props.yMax, props.yRef, props.height < 200 ? 3 : 4))
const inside = (p) => p.x >= xs.value.lo - 1e-9 && p.x <= xs.value.hi + 1e-9 && p.y >= ys.value.lo - 1e-9 && p.y <= ys.value.hi + 1e-9
const shown = computed(() => pts.value.filter((p) => !hidden.value.includes(p.g.label) && inside(p)))

const padT = computed(() => (props.yLabel ? 32 : 14))
const padB = computed(() => (props.xLabel ? 46 : 26))
const padL = computed(() => Math.max(28, Math.max(...ys.value.ticks.map((t) => textWidth(ty(t))), 0) + 12))
const padR = computed(() => Math.max(20, textWidth(tx(xs.value.ticks[xs.value.ticks.length - 1])) / 2 + 4))
const plotW = computed(() => Math.max(40, W.value - padL.value - padR.value))
const plotH = computed(() => Math.max(40, props.height - padT.value - padB.value))
const base = computed(() => padT.value + plotH.value)
const sx = (v) => padL.value + ((v - xs.value.lo) / (xs.value.hi - xs.value.lo || 1)) * plotW.value
const sy = (v) => padT.value + (1 - (v - ys.value.lo) / (ys.value.hi - ys.value.lo || 1)) * plotH.value
/** Every tick gets a gridline; labels are thinned when they would touch. */
const xTicks = computed(() => {
  const ts = xs.value.ticks
  const gap = ts.length > 1 ? sx(ts[1]) - sx(ts[0]) : plotW.value
  const every = Math.max(1, Math.ceil((Math.max(...ts.map((t) => textWidth(tx(t))), 12) + 14) / gap))
  return ts.map((t, i) => ({ t, x: sx(t), text: i % every === 0 ? String(tx(t) ?? '') : '' })) // a string, so a 0 still prints
})

/* ---- dots: 10px across (8px of colour inside a 2px surface ring), or sized by area up to 24px ---- */
const R = 5, R_MAX = 13
const sizeTop = computed(() => Math.max(0, ...pts.value.map((p) => p.size || 0)))
const sized = computed(() => sizeTop.value > 0)
const radius = (p) => (sized.value ? R + (R_MAX - R) * Math.sqrt(Math.max(0, p.size || 0) / sizeTop.value) : R)
/** Largest first, so a small dot is never buried under a big one. */
const dots = computed(() => [...shown.value].sort((a, b) => radius(b) - radius(a) || a.i - b.i).map((p) => ({ p, cx: sx(p.x), cy: sy(p.y), r: radius(p) })))

const within = (v, a) => v != null && v >= a.lo - 1e-9 && v <= a.hi + 1e-9
const xRefOn = computed(() => !empty.value && within(props.xRef, xs.value))
const yRefOn = computed(() => !empty.value && within(props.yRef, ys.value))
/** Least-squares line through the visible dots, drawn across their x range and cut off at the edges of the plot. */
const trendLine = computed(() => {
  const ps = shown.value
  if (!props.trend || ps.length < 2) return null
  const n = ps.length, mx = ps.reduce((s, p) => s + p.x, 0) / n, my = ps.reduce((s, p) => s + p.y, 0) / n
  let sxx = 0, sxy = 0
  for (const p of ps) { sxx += (p.x - mx) ** 2; sxy += (p.x - mx) * (p.y - my) }
  if (!sxx) return null
  const m = sxy / sxx, b = my - m * mx
  let x1 = Math.min(...ps.map((p) => p.x)), x2 = Math.max(...ps.map((p) => p.x))
  if (m) {
    const a = (ys.value.lo - b) / m, c = (ys.value.hi - b) / m
    x1 = Math.max(x1, Math.min(a, c)); x2 = Math.min(x2, Math.max(a, c))
  }
  if (!(x2 > x1)) return null
  return { x1: sx(x1), y1: sy(m * x1 + b), x2: sx(x2), y2: sy(m * x2 + b) }
})

/* ---- hover and keyboard read-out ---- */
const REACH = 24
const active = ref(null) // index into `points`
const tip = ref(null)
const tipBox = ref({ w: 176, h: 84 })
const act = computed(() => (active.value == null ? null : shown.value.find((p) => p.i === active.value) || null))
function onMove(e) {
  if (empty.value) return
  const r = e.currentTarget.getBoundingClientRect()
  // The rect and the pointer share the page zoom, so the ratios are safe.
  const px = ((e.clientX - r.left) / r.width) * W.value, py = ((e.clientY - r.top) / r.height) * props.height
  let best = null, near = Infinity
  for (const p of shown.value) {
    // Measured from the edge of a default dot, so a big dot is as easy to hit as a small one.
    const d = Math.hypot(sx(p.x) - px, sy(p.y) - py) - (radius(p) - R)
    if (d < near) { near = d; best = p }
  }
  active.value = best && near <= REACH ? best.i : null
}
const byX = computed(() => [...shown.value].sort((a, b) => a.x - b.x || a.y - b.y || a.i - b.i).map((p) => p.i))
const byY = computed(() => [...shown.value].sort((a, b) => a.y - b.y || a.x - b.x || a.i - b.i).map((p) => p.i))
function onKey(e) {
  if (!shown.value.length) return
  if (e.key === 'Escape') { active.value = null; return }
  const dir = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]
  const order = e.key === 'ArrowUp' || e.key === 'ArrowDown' ? byY.value : byX.value
  let go
  if (e.key === 'Home') go = 0
  else if (e.key === 'End') go = order.length - 1
  else if (dir) { const at = order.indexOf(active.value); go = at < 0 ? (dir > 0 ? 0 : order.length - 1) : at + dir }
  else return
  e.preventDefault()
  active.value = order[Math.max(0, Math.min(order.length - 1, go))]
}
watch(active, () => nextTick(() => { if (tip.value) tipBox.value = { w: tip.value.offsetWidth, h: tip.value.offsetHeight } }), { flush: 'post' })
watch(shown, (s) => { if (active.value != null && !s.some((p) => p.i === active.value)) active.value = null })
const tipStyle = computed(() => {
  const p = act.value
  if (!p) return {}
  const { w, h } = tipBox.value
  return { left: tipLeft(sx(p.x), w, W.value, radius(p) + 10) + 'px', top: Math.max(0, Math.min(sy(p.y) - h / 2, props.height - h)) + 'px' }
})
const xName = computed(() => props.xLabel || 'X')
const yName = computed(() => props.yLabel || 'Y')
const sizeName = computed(() => props.sizeLabel || 'Size')
const sentence = (p) => `${p.label}${groups.value.length > 1 ? `, ${p.series || p.g.label}` : ''}: ${xName.value} ${fx(p.x)}, ${yName.value} ${fy(p.y)}${sized.value ? `, ${sizeName.value} ${fs(p.size)}` : ''}`
const aria = computed(() => props.label || (empty.value ? props.emptyText : `Scatter chart of ${yName.value} against ${xName.value} for ${pts.value.length} ${pts.value.length === 1 ? 'item' : 'items'}. Use the arrow keys to read each one.`))
const keyOn = computed(() => (props.legend && groups.value.length > 1) || (!empty.value && (sized.value || xRefOn.value || yRefOn.value || !!trendLine.value)))
</script>
<template>
  <div class="relative w-full min-w-0">
    <!-- The svg is taken out of the flow so its own width never props the container open: the chart always follows its parent. -->
    <div ref="el" class="relative rounded-md outline-none focus-visible:focus-ring" :style="{ height: height + 'px' }" :tabindex="empty ? undefined : 0" role="group" :aria-label="aria"
      @keydown="onKey" @blur="active = null">
      <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" class="absolute left-0 top-0 block touch-pan-y select-none" aria-hidden="true" @pointermove="onMove" @pointerdown="onMove" @pointerleave="active = null">
        <text v-if="yLabel" x="0" y="12" class="fill-ink-3 text-[11.5px] font-medium">{{ yLabel }}</text>
        <!-- y axis -->
        <g v-for="t in (empty ? ys.ticks.slice(0, 1) : ys.ticks)" :key="'y' + t">
          <line :x1="padL" :x2="W - padR" :y1="sy(t)" :y2="sy(t)" :class="t === ys.lo ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
          <text v-if="!empty" :x="padL - 8" :y="sy(t)" dy="0.32em" text-anchor="end" class="num fill-ink-4 text-[11px]">{{ ty(t) }}</text>
        </g>
        <text v-if="xLabel" :x="padL + plotW / 2" :y="height - 6" text-anchor="middle" class="fill-ink-3 text-[11.5px] font-medium">{{ xLabel }}</text>
        <template v-if="!empty">
          <!-- x axis -->
          <g v-for="t in xTicks" :key="'x' + t.t">
            <line :x1="t.x" :x2="t.x" :y1="padT" :y2="base" :class="t.t === xs.lo ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
            <text v-if="t.text" :x="t.x" :y="base + 17" text-anchor="middle" class="num fill-ink-4 text-[11px]">{{ t.text }}</text>
          </g>
          <!-- reference lines and trend -->
          <line v-if="yRefOn" data-ref="y" :x1="padL" :x2="W - padR" :y1="sy(yRef)" :y2="sy(yRef)" class="stroke-ink-3" stroke-width="1.25" stroke-dasharray="5 4" />
          <line v-if="xRefOn" data-ref="x" :x1="sx(xRef)" :x2="sx(xRef)" :y1="padT" :y2="base" class="stroke-ink-3" stroke-width="1.25" stroke-dasharray="5 4" />
          <line v-if="trendLine" data-trend v-bind="trendLine" class="stroke-ink-3" stroke-width="2" stroke-linecap="round" />
          <!-- guides from the active dot to both axes -->
          <g v-if="act" class="stroke-ink-4" stroke-width="1">
            <line :x1="padL" :x2="sx(act.x)" :y1="sy(act.y)" :y2="sy(act.y)" />
            <line :x1="sx(act.x)" :x2="sx(act.x)" :y1="sy(act.y)" :y2="base" />
          </g>
          <circle v-for="d in dots" :key="d.p.i" data-dot :cx="d.cx" :cy="d.cy" :r="d.r" fill="currentColor" stroke-width="2" :class="[d.p.g.cls, 'stroke-surface']" />
          <g v-if="act" data-active :class="act.g.cls">
            <circle :cx="sx(act.x)" :cy="sy(act.y)" :r="radius(act) + 5" fill="currentColor" fill-opacity="0.22" />
            <circle :cx="sx(act.x)" :cy="sy(act.y)" :r="radius(act) + 0.5" fill="currentColor" class="stroke-surface" stroke-width="2" />
          </g>
        </template>
        <text v-else :x="padL + plotW / 2" :y="padT + plotH / 2" text-anchor="middle" class="fill-ink-4 text-[12.5px]">{{ emptyText }}</text>
      </svg>
      <div v-if="act" ref="tip" data-tip :class="TIP" :style="tipStyle">
        <div :class="['font-semibold text-ink', groups.length > 1 ? '' : 'mb-1']">{{ act.label }}</div>
        <div v-if="groups.length > 1" class="mb-1 flex items-center gap-1.5 text-ink-3"><i :class="['size-2 shrink-0 rounded-full', act.g.bg]" /><span class="min-w-0 truncate">{{ act.series || act.g.label }}</span></div>
        <div class="flex items-center gap-3 py-px"><span class="min-w-0 flex-1 truncate text-ink-3">{{ xName }}</span><b class="num font-semibold text-ink">{{ fx(act.x) }}</b></div>
        <div class="flex items-center gap-3 py-px"><span class="min-w-0 flex-1 truncate text-ink-3">{{ yName }}</span><b class="num font-semibold text-ink">{{ fy(act.y) }}</b></div>
        <div v-if="sized" class="flex items-center gap-3 py-px"><span class="min-w-0 flex-1 truncate text-ink-3">{{ sizeName }}</span><b class="num font-semibold text-ink">{{ fs(act.size) }}</b></div>
      </div>
      <p class="sr-only" aria-live="polite">{{ act ? sentence(act) : '' }}</p>
    </div>
    <div v-if="keyOn" class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5" :style="{ paddingLeft: padL - 4 + 'px' }">
      <ChartLegend v-if="legend && groups.length > 1" v-model:hidden="hidden" :items="groups" kind="dot" toggle />
      <template v-if="!empty">
        <span v-if="sized" class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><span class="inline-flex items-center gap-0.5"><i class="size-1.5 rounded-full bg-ink-4" /><i class="size-3 rounded-full bg-ink-4" /></span>Dot size{{ sizeLabel ? ': ' + sizeLabel : '' }}</span>
        <span v-if="yRefOn" class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><i class="w-3.5 border-t-[1.5px] border-dashed border-ink-3" />{{ yRefLabel }}<b class="num font-semibold text-ink">{{ fy(yRef) }}</b></span>
        <span v-if="xRefOn" class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><i class="h-3.5 border-l-[1.5px] border-dashed border-ink-3" />{{ xRefLabel }}<b class="num font-semibold text-ink">{{ fx(xRef) }}</b></span>
        <span v-if="trendLine" class="inline-flex items-center gap-1.5 px-1 text-[12.5px] text-ink-3"><i class="h-0.5 w-3.5 rounded-full bg-ink-3" />{{ trendLabel }}</span>
      </template>
    </div>
    <table class="sr-only">
      <caption>{{ label || `${yName} against ${xName}` }}</caption>
      <thead><tr><th scope="col">Item</th><th v-if="groups.length > 1" scope="col">Series</th><th scope="col">{{ xName }}</th><th scope="col">{{ yName }}</th><th v-if="sized" scope="col">{{ sizeName }}</th></tr></thead>
      <tbody><tr v-for="p in pts" :key="p.i"><th scope="row">{{ p.label }}</th><td v-if="groups.length > 1">{{ p.series || p.g.label }}</td><td>{{ fx(p.x) }}</td><td>{{ fy(p.y) }}</td><td v-if="sized">{{ fs(p.size) }}</td></tr></tbody>
    </table>
  </div>
</template>
