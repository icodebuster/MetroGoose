<script setup>
/**
 * How a starting figure becomes a final one through additions and subtractions: cost to margin to sell price, or last year's revenue to this year's.
 * <WaterfallChart :steps="[{ label: 'Cost', value: 48200, kind: 'total' }, { label: 'Margin', value: 14460 }, { label: 'Discount', value: -3100 }, { label: 'Sell price', kind: 'total' }]" :format="money" />
 * steps: [{ label, value, kind?: 'total' | 'subtotal' }], in reading order. A plain step floats from the running total: a positive value rises, a negative one falls.
 * A total or subtotal sits on the baseline. Leave its value out and it shows the running total so far; give it a value and the running total
 * restarts from there (the opening figure).
 * good: up (default: rises green, falls red) | down (a cost walk, where a rise is bad news) | none (rises teal, falls violet: a build-up that is neither).
 * Direction never rests on colour alone: a rise has a rounded top and a + on its value, a fall has a rounded foot and a minus. Totals are neutral.
 * format: (n) => string for the bar values, the read-out and the table. tick-format: (n) => string for the axis (compact numbers by default).
 * Both are only ever given a positive number: the chart adds the sign itself.
 * A value is printed inside its bar when it fits and above it otherwise. When any value is too wide for its slot the whole chart switches to
 * the axis format, and one that still does not fit drops out (the read-out and the table still carry it). Step names wrap under their bars on up to three lines; when a word cannot fit its slot
 * (many steps, a phone) they all slant instead, so none is broken or left out.
 * height: px, including the step names. The axis always includes zero and extends below it when the running total goes negative.
 * legend: the key under the plot (default on). up-label / down-label rename Increase and Decrease there and in the read-out.
 * Hover, or focus the chart and use the arrow keys, to read a step's change and the running total. Screen readers get the same numbers as a table.
 * To compare over and under against a budget by category use VarianceChart; for totals per period use ColumnChart.
 */
import { computed, nextTick, ref, watch } from 'vue'
import { TIP, barPath, compact, niceTicks, seriesClass, textWidth, tipLeft, useWidth } from '@/lib/charts'
const props = defineProps({
  steps: { type: Array, required: true },
  height: { type: Number, default: 260 },
  good: { type: String, default: 'up' },
  format: Function,
  tickFormat: Function,
  legend: { type: Boolean, default: true },
  upLabel: { type: String, default: 'Increase' },
  downLabel: { type: String, default: 'Decrease' },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth()
const num = (v) => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v))
const r6 = (v) => Math.round(v * 1e6) / 1e6
const f = (v) => (props.format ? props.format(v) : Number(v).toLocaleString('en-AU'))
const tk = (v) => (props.tickFormat ? props.tickFormat(v) : compact(v))
/** Formatters only see positive numbers and the chart adds the sign, so a money format never prints "$-3K". */
const val = (v, fn = f) => (v < 0 ? '-' + fn(-v) : fn(v))
const signed = (v, fn = f) => (v > 0 ? '+' + fn(v) : val(v, fn))

/* Colour by direction. Totals and steps that change nothing are neutral, drawn in text tokens. */
const TONES = { up: ['green', 'red'], down: ['red', 'green'], none: ['teal', 'violet'] }
const TOTAL = { text: 'text-ink-2 dark:text-ink-3', bg: 'bg-ink-2 dark:bg-ink-3', on: 'text-surface' }
const FLAT = { text: 'text-ink-4', bg: 'bg-ink-4', on: 'text-surface' }
const tones = computed(() => { const [up, down] = TONES[props.good] || TONES.up; return { up: seriesClass(up), down: seriesClass(down), total: TOTAL, flat: FLAT } })

const rows = computed(() => {
  let run = 0
  return (props.steps || []).map((s, i) => {
    const kind = s?.kind === 'total' || s?.kind === 'subtotal' ? s.kind : 'step'
    const raw = num(s?.value)
    const from = kind === 'step' ? run : 0
    run = r6(kind === 'step' ? run + (raw ?? 0) : raw ?? run)
    const change = kind === 'step' ? raw ?? 0 : null
    const dir = kind !== 'step' ? 'total' : change > 0 ? 'up' : change < 0 ? 'down' : 'flat'
    return { label: String(s?.label ?? ''), i, kind, dir, from, to: run, change, total: run, c: tones.value[dir] }
  })
})
const n = computed(() => rows.value.length)
const empty = computed(() => !n.value)
const opening = computed(() => (rows.value[0]?.kind !== 'step' ? rows.value[0] : null))
const word = (r) => (r.kind === 'total' ? 'Total' : r.kind === 'subtotal' ? 'Subtotal' : r.dir === 'up' ? props.upLabel : r.dir === 'down' ? props.downLabel : 'No change')

/** The axis runs from the lowest to the highest point any bar reaches, always through zero, on niceTicks steps. */
const scale = computed(() => {
  const ends = rows.value.flatMap((r) => [r.from, r.to])
  const lo = Math.min(0, ...ends)
  let hi = Math.max(0, ...ends)
  if (hi === lo) hi = lo + 1
  const snap = (step) => [Math.floor(lo / step + 1e-9) * step, Math.ceil(hi / step - 1e-9) * step]
  let step = niceTicks(hi - lo, 4).step
  let [a, b] = snap(step)
  // Snapping both ends outward can leave too many gridlines: take the next step size up until there are five gaps or fewer.
  for (let k = 0; k < 3 && (b - a) / step > 5.5; k++) { step = niceTicks(b - a, 4).step; [a, b] = snap(step) }
  const ticks = []
  for (let v = a; v <= b + step / 1e6; v += step) ticks.push(r6(v))
  return { lo: a, hi: b, ticks }
})

const PAD_T = 20, PAD_R = 8, CH = 6.4
const padL = computed(() => Math.max(28, Math.max(...scale.value.ticks.map((t) => textWidth(val(t, tk))), 0) + 12))
const plotW = computed(() => Math.max(40, W.value - padL.value - PAD_R))
const band = computed(() => plotW.value / Math.max(1, n.value))
const cx = (i) => padL.value + band.value * (i + 0.5)
/**
 * Step names. They wrap under their bar, on up to three lines, as long as every word fits its slot. When one does not
 * (many steps, a phone), all of them slant instead, so no name is ever broken mid-word or thinned out.
 */
function linesFor(text, per) {
  let lines = 1, cur = 0
  for (const wd of String(text).split(/\s+/).filter(Boolean)) {
    if (wd.length > per) return 99
    if (cur && cur + 1 + wd.length <= per) { cur += 1 + wd.length; continue }
    if (cur) lines++
    cur = wd.length
  }
  return lines
}
const nameLines = computed(() => Math.max(1, ...rows.value.map((r) => linesFor(r.label, Math.floor((band.value - 6) / CH)))))
const slant = computed(() => nameLines.value > 3)
const SIN = 0.643, COS = 0.766 // 40 degrees
const slanted = computed(() => rows.value.map((r) => {
  // A slanted name runs down and to the left of its bar: it gets what room there is before the left edge, 18 characters at most.
  const max = Math.max(3, Math.min(18, Math.floor((cx(r.i) - 2) / (CH * COS))))
  return { i: r.i, x: cx(r.i) + 4, text: r.label.length > max ? r.label.slice(0, max - 1).trimEnd() + '…' : r.label }
}))
const padB = computed(() => (slant.value ? Math.ceil(20 + Math.max(...slanted.value.map((s) => s.text.length), 1) * CH * SIN) : 12 + nameLines.value * 14))
const plotH = computed(() => Math.max(40, props.height - PAD_T - padB.value))
const base = computed(() => PAD_T + plotH.value)
const y = (v) => { const { lo, hi } = scale.value; return PAD_T + (1 - (v - lo) / (hi - lo || 1)) * plotH.value }
/** Bars are capped at 24px: the rest of the slot is air. */
const barW = computed(() => Math.max(4, Math.min(24, band.value * 0.6)))

/** A bar that hangs down from where it starts: square top, rounded foot (barPath in lib/charts is the rising one). */
function hangPath(x, top, w, h, r = 4) {
  if (h <= 0 || w <= 0) return ''
  const k = Math.min(r, w / 2, h)
  return `M${x} ${top}V${top + h - k}Q${x} ${top + h} ${x + k} ${top + h}H${x + w - k}Q${x + w} ${top + h} ${x + w} ${top + h - k}V${top}Z`
}
const bars = computed(() => rows.value.map((r) => {
  const w = barW.value, x = cx(r.i) - w / 2
  const y0 = y(r.from), y1 = y(r.to)
  // A step that changes nothing is a short mark at the running total; a total of zero draws nothing.
  if (r.to === r.from) return { ...r, top: y0, h: 0, d: r.kind === 'step' ? `M${x} ${y0 - 1}h${w}v2h${-w}Z` : '' }
  const rising = r.to > r.from
  const h = Math.max(2, Math.abs(y1 - y0))
  const top = rising ? y0 - h : y0
  return { ...r, top, h, d: rising ? barPath(x, top, w, h) : hangPath(x, top, w, h) }
}))
/**
 * The value of each bar: inside it when it fits, above it otherwise. The whole chart uses one format: the full one when
 * every value fits its slot, the axis one when any does not. A value that still does not fit is left to the read-out and the table.
 */
const tags = computed(() => {
  const text = (b, fn) => (b.kind === 'step' ? signed(b.change, fn) : val(b.total, fn))
  const inside = (b, t) => b.h >= 18 && textWidth(t, 6.6) <= barW.value - 3
  const above = (t) => textWidth(t, 6.8) <= band.value - 4
  const fn = bars.value.every((b) => inside(b, text(b, f)) || above(text(b, f))) ? f : tk
  return bars.value.map((b) => {
    const t = text(b, fn), ins = inside(b, t)
    if (!ins && !above(t)) return null
    return { i: b.i, text: t, x: cx(b.i), y: ins ? b.top + b.h / 2 : b.top - 6, dy: ins ? '0.35em' : 0, cls: ins ? b.c.on : 'text-ink-2' }
  }).filter(Boolean)
})
/** Hairlines carrying the running total from one bar to the next. A total that restarts the count gets none. */
const links = computed(() => rows.value.slice(0, -1).map((r, i) => {
  const next = rows.value[i + 1]
  if (next.kind !== 'step' && Math.abs(next.total - r.total) > 1e-6) return null
  return { i, x1: cx(i) + barW.value / 2, x2: cx(i + 1) - barW.value / 2, y: y(r.total) }
}).filter(Boolean))
const key = computed(() => {
  const has = (d) => rows.value.some((r) => r.dir === d)
  return [has('up') && { k: 'up', label: props.upLabel }, has('down') && { k: 'down', label: props.downLabel }, has('total') && { k: 'total', label: 'Total' }].filter(Boolean)
})
const CLAMP = { 1: 'line-clamp-1', 2: 'line-clamp-2', 3: 'line-clamp-3' }

/* ---- hover and keyboard read-out ---- */
const active = ref(null)
const tip = ref(null)
const tipBox = ref({ w: 170, h: 72 })
function onMove(e) {
  if (empty.value) return
  const r = e.currentTarget.getBoundingClientRect()
  const px = ((e.clientX - r.left) / r.width) * W.value // the rect and the pointer share the page zoom, so the ratio is safe
  active.value = Math.max(0, Math.min(n.value - 1, Math.floor((px - padL.value) / band.value)))
}
function onKey(e) {
  if (empty.value) return
  const cur = active.value ?? -1
  const go = { ArrowLeft: active.value == null ? n.value - 1 : cur - 1, ArrowRight: cur + 1, Home: 0, End: n.value - 1 }[e.key]
  if (go != null) { e.preventDefault(); active.value = Math.max(0, Math.min(n.value - 1, go)) }
  else if (e.key === 'Escape') active.value = null
}
watch(active, () => nextTick(() => { if (tip.value) tipBox.value = { w: tip.value.offsetWidth, h: tip.value.offsetHeight } }), { flush: 'post' })
watch(n, () => { active.value = null })
const act = computed(() => (active.value == null ? null : rows.value[active.value] || null))
/**
 * Beside the step, like the other charts. Up top it would often sit on the next bars and their values, and a waterfall
 * usually has clear air under its floating steps, so it takes whichever of the two spots covers less.
 */
const tipStyle = computed(() => {
  if (active.value == null) return {}
  const { w, h } = tipBox.value
  const left = tipLeft(cx(active.value), w, W.value, band.value / 2 + 6)
  const covered = (top) => bars.value.reduce((sum, b) => {
    const x0 = padL.value + band.value * b.i
    if (b.i === active.value || x0 + band.value <= left || x0 >= left + w) return sum
    return sum + Math.max(0, Math.min(top + h, b.top + b.h) - Math.max(top, b.top - 16)) // 16px above a bar is its value
  }, 0)
  const high = PAD_T, low = Math.max(PAD_T, base.value - h - 6)
  return { left: left + 'px', top: (covered(low) < covered(high) ? low : high) + 'px' }
})
const aria = computed(() => {
  if (props.label) return props.label
  if (empty.value) return props.emptyText
  const a = rows.value[0], z = rows.value[n.value - 1]
  return `Waterfall chart from ${a.label} ${val(a.total)} to ${z.label} ${val(z.total)} in ${n.value} steps. Use the arrow keys to read each step.`
})
</script>
<template>
  <div class="relative w-full min-w-0">
    <!-- The svg is taken out of the flow so its own width never props the container open: the chart always follows its parent. -->
    <div ref="el" class="relative rounded-md outline-none focus-visible:focus-ring" :style="{ height: height + 'px' }" :tabindex="empty ? undefined : 0" role="group" :aria-label="aria"
      @keydown="onKey" @blur="active = null">
      <svg :width="W" :height="height" :viewBox="`0 0 ${W} ${height}`" class="absolute left-0 top-0 block touch-pan-y select-none" aria-hidden="true" @pointermove="onMove" @pointerdown="onMove" @pointerleave="active = null">
        <rect v-if="active != null && !empty" :x="padL + band * active" :y="PAD_T" :width="band" :height="plotH" rx="4" class="fill-surface-3" />
        <g v-for="t in (empty ? [0] : scale.ticks)" :key="t">
          <line :x1="padL" :x2="W - PAD_R" :y1="empty ? base : y(t)" :y2="empty ? base : y(t)" :class="t === 0 ? 'stroke-line-strong' : 'stroke-line'" stroke-width="1" />
          <text :x="padL - 8" :y="empty ? base : y(t)" dy="0.32em" text-anchor="end" class="num fill-ink-4 text-[11px]">{{ val(t, tk) }}</text>
        </g>
        <template v-if="!empty">
          <line v-for="l in links" :key="l.i" data-link :x1="l.x1" :x2="l.x2" :y1="l.y" :y2="l.y" class="stroke-ink-4" stroke-width="1" />
          <template v-for="b in bars" :key="b.i">
            <path v-if="b.d" :d="b.d" :data-bar="b.dir" fill="currentColor" :class="[b.c.text, 'transition-opacity duration-150 motion-reduce:transition-none', active != null && active !== b.i && 'opacity-40']" />
          </template>
          <text v-for="t in tags" :key="t.i" data-tag :x="t.x" :y="t.y" :dy="t.dy" text-anchor="middle" fill="currentColor" :class="['num text-[11px] font-semibold', t.cls]">{{ t.text }}</text>
          <template v-if="slant">
            <text v-for="s in slanted" :key="s.i" data-name :x="s.x" :y="base + 14" text-anchor="end" :transform="`rotate(-40 ${s.x} ${base + 14})`"
              :class="['text-[11.5px]', active === s.i ? 'fill-ink font-semibold' : rows[s.i].kind === 'step' ? 'fill-ink-3' : 'fill-ink-2 font-semibold']">{{ s.text }}</text>
          </template>
        </template>
        <text v-else :x="padL + plotW / 2" :y="PAD_T + plotH / 2" text-anchor="middle" class="fill-ink-4 text-[12.5px]">{{ emptyText }}</text>
      </svg>
      <!-- Step names are HTML so they can wrap; the table below names them for screen readers. -->
      <div v-if="!empty && !slant" aria-hidden="true" class="pointer-events-none absolute grid" :style="{ left: padL + 'px', width: plotW + 'px', top: base + 7 + 'px', gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }">
        <span v-for="r in rows" :key="r.i" data-name :class="['px-[3px] text-center text-[11.5px] leading-[14px] [overflow-wrap:anywhere]', CLAMP[nameLines], active === r.i ? 'font-semibold text-ink' : r.kind === 'step' ? 'text-ink-3' : 'font-semibold text-ink-2']">{{ r.label }}</span>
      </div>
      <div v-if="act" ref="tip" data-tip :class="TIP" :style="tipStyle">
        <div class="mb-1 font-semibold text-ink">{{ act.label }}</div>
        <div class="flex items-center gap-2 py-px">
          <i v-if="act.dir === 'total' || act.dir === 'flat'" :class="['size-2 shrink-0 rounded-[2px]', act.c.bg]" />
          <svg v-else viewBox="0 0 10 10" :class="['size-2.5 shrink-0', act.c.text]"><path :d="act.dir === 'up' ? 'M5 1 9.5 9h-9Z' : 'M5 9 .5 1h9Z'" fill="currentColor" /></svg>
          <span class="min-w-0 flex-1 truncate text-ink-3">{{ word(act) }}</span>
          <b class="num font-semibold text-ink">{{ act.kind === 'step' ? signed(act.change) : val(act.total) }}</b>
        </div>
        <div v-if="act.kind === 'step'" class="flex items-center gap-2 py-px">
          <span class="flex-1 text-ink-3">Running total</span><b class="num font-semibold text-ink">{{ val(act.total) }}</b>
        </div>
        <div v-else-if="opening && act.i > 0" class="flex items-center gap-2 py-px">
          <span class="min-w-0 flex-1 truncate text-ink-3">Since {{ opening.label }}</span><b class="num font-semibold text-ink">{{ signed(r6(act.total - opening.total)) }}</b>
        </div>
      </div>
    </div>
    <ul v-if="legend && key.length > 1" class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[12.5px] text-ink-3" :style="{ paddingLeft: padL + 'px' }">
      <li v-for="k in key" :key="k.k" class="inline-flex min-w-0 items-center gap-1.5">
        <i v-if="k.k === 'total'" :class="['size-2.5 shrink-0 rounded-[3px]', tones.total.bg]" />
        <svg v-else viewBox="0 0 10 10" :class="['size-2.5 shrink-0', tones[k.k].text]" aria-hidden="true"><path :d="k.k === 'up' ? 'M5 1 9.5 9h-9Z' : 'M5 9 .5 1h9Z'" fill="currentColor" /></svg>
        <span class="min-w-0 truncate">{{ k.label }}</span>
      </li>
    </ul>
    <table class="sr-only">
      <caption>{{ label || 'Chart data' }}</caption>
      <thead><tr><th scope="col">Step</th><th scope="col">Change</th><th scope="col">Running total</th></tr></thead>
      <tbody><tr v-for="r in rows" :key="r.i"><th scope="row">{{ r.label }}</th><td>{{ r.kind === 'step' ? signed(r.change) : word(r) }}</td><td>{{ val(r.total) }}</td></tr></tbody>
    </table>
  </div>
</template>
