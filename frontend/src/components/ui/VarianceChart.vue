<script setup>
/**
 * Over and under a centre line: actual against budget by cost type, or this quarter against last by division.
 * <VarianceChart :data="[{ label: 'Labour', actual: 68400, budget: 64000 }, { label: 'Materials', actual: 45100, budget: 48900 }]" over-label="Over budget" under-label="Under budget" :format="money" />
 * data: [{ label, value }] where value is the variance, or [{ label, actual, budget }] and the chart works it out (actual minus budget)
 * and shows both figures in the read-out, with the variance as a share of the budget.
 * Bars grow right of the centre line for over and left for under, on one symmetric axis. Each prints its value, with its sign, at its end.
 * good: under (default: spending under budget is good news) | over (sales over target). The good side is green, the other red.
 * Side, sign and the word in the read-out say the same thing, so the chart never rests on colour alone.
 * over-label / under-label: what the two sides are called, above the axis and in the read-out ("Over budget", "Under budget").
 * actual-label / budget-label: what the two figures are called in the read-out and the table ("This quarter", "Last quarter").
 * sort: none (default, the order given) | value (most over first, missing figures last).
 * format: (n) => string for values. tick-format: (n) => string for the axis (compact numbers by default). Both are only ever given a positive
 * number: the chart adds the sign itself.
 * max: fixes the axis at plus and minus that figure, so several charts share one scale; a longer bar stops at the edge and still prints its value.
 * label-width: px of the label column. Under about 450px wide the label moves above its bar and the axis keeps only its end and centre labels.
 * A variance of zero draws no bar and reads "No variance"; a missing figure shows a dash and reads "No figure". empty-text shows when nothing has a figure.
 * Hover, or focus the chart and use the up and down arrow keys, to read a row. Screen readers get the same numbers as a table.
 * To explain how one total became another, step by step, use WaterfallChart; to rank plain values use HBarChart.
 */
import { computed, nextTick, ref, watch } from 'vue'
import { TIP, compact, niceTicks, seriesClass, textWidth, tipLeft } from '@/lib/charts'
const props = defineProps({
  data: { type: Array, required: true },
  good: { type: String, default: 'under' },
  sort: { type: String, default: 'none' },
  format: Function,
  tickFormat: Function,
  max: Number,
  labelWidth: { type: Number, default: 140 },
  overLabel: { type: String, default: 'Over' },
  underLabel: { type: String, default: 'Under' },
  actualLabel: { type: String, default: 'Actual' },
  budgetLabel: { type: String, default: 'Budget' },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const num = (v) => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v))
const r6 = (v) => Math.round(v * 1e6) / 1e6
const f = (v) => (props.format ? props.format(v) : Number(v).toLocaleString('en-AU'))
const tk = (v) => (props.tickFormat ? props.tickFormat(v) : compact(v))
/** Formatters only see positive numbers and the chart adds the sign, so a money format never prints "$-3K". */
const val = (v, fn = f) => (v == null ? '-' : v < 0 ? '-' + fn(-v) : fn(v))
const signed = (v, fn = f) => (v > 0 ? '+' + fn(v) : val(v, fn))

/* Green and red here mean good and bad, which is the one thing lib/charts reserves them for. */
const side = computed(() => (props.good === 'over' ? { over: seriesClass('green'), under: seriesClass('red') } : { over: seriesClass('red'), under: seriesClass('green') }))
const rows = computed(() => {
  const list = (props.data || []).map((d, i) => {
    const pair = d != null && (d.actual !== undefined || d.budget !== undefined)
    const actual = num(d?.actual), budget = num(d?.budget)
    const v = pair ? (actual == null || budget == null ? null : r6(actual - budget)) : num(d?.value)
    const kind = v == null ? 'none' : v > 0 ? 'over' : v < 0 ? 'under' : 'even'
    return { label: String(d?.label ?? ''), i, pair, actual, budget, v, kind, share: pair && v != null && budget ? Math.abs(v / budget) * 100 : null }
  })
  return props.sort === 'value' ? [...list].sort((a, b) => (b.v ?? -Infinity) - (a.v ?? -Infinity)) : list
})
const n = computed(() => rows.value.length)
const empty = computed(() => !rows.value.some((r) => r.v != null))
const hasPair = computed(() => rows.value.some((r) => r.pair))
const word = (r) => (r.kind === 'over' ? props.overLabel : r.kind === 'under' ? props.underLabel : r.kind === 'even' ? 'No variance' : 'No figure')
const shareText = (p) => (p < 10 ? Math.round(p * 10) / 10 : Math.round(p)) + '%'

/** One axis, the same distance either side of zero. */
const scale = computed(() => {
  const peak = Math.max(0, ...rows.value.map((r) => Math.abs(r.v ?? 0)))
  if (props.max > 0) return { hi: props.max, pos: niceTicks(props.max, 2).ticks.filter((v) => v > 0 && v <= props.max) }
  if (!peak) return { hi: 1, pos: [] }
  const t = niceTicks(peak, 2)
  return { hi: t.max, pos: t.ticks.filter((v) => v > 0) }
})
const ticks = computed(() => [...scale.value.pos.map((v) => -v).reverse(), 0, ...scale.value.pos])
const at = (v) => 50 + Math.max(-1, Math.min(1, v / scale.value.hi)) * 50
const drawn = computed(() => rows.value.map((r) => {
  const w = r.v ? Math.min(1, Math.abs(r.v) / scale.value.hi) * 50 : 0
  const left = r.v != null && r.v < 0
  return { ...r, w, text: signed(r.v), c: r.kind === 'over' ? side.value.over : r.kind === 'under' ? side.value.under : null,
    textAt: left ? { right: `calc(${50 + w}% + 6px)` } : { left: `calc(${50 + w}% + 6px)` } }
}))
/** Room either side of the axis for the value printed past the end of the longest bar (and for half an end tick label). */
const pad = computed(() => Math.ceil(Math.max(28, Math.max(...drawn.value.map((r) => textWidth(r.text, 7.4)), 0) + 12, Math.max(...ticks.value.map((t) => textWidth(signed(t, tk))), 0) / 2 + 2)))
const lane = computed(() => ({ marginLeft: pad.value + 'px', marginRight: pad.value + 'px' }))
const GRID = 'grid grid-cols-1 px-1 @md:grid-cols-[var(--lw)_minmax(0,1fr)] @md:gap-x-3'

/* ---- hover and keyboard read-out ---- */
const root = ref(null)
const active = ref(null)
const tip = ref(null)
const spot = ref({ x: 0, top: 0, bottom: 0, W: 0, H: 0 })
const box = ref({ w: 180, h: 96 })
function locate(k, clientX) {
  const el = root.value, li = el?.querySelector(`[data-row="${k}"]`)
  if (!li) return
  const W = el.clientWidth, r = el.getBoundingClientRect(), ln = li.lastElementChild
  // The rect and the pointer share the page zoom, so the ratio is safe. From the keyboard the read-out sits at the centre line.
  const x = clientX == null ? ln.offsetLeft + ln.offsetWidth / 2 : ((clientX - r.left) / (r.width || 1)) * W
  spot.value = { x, top: li.offsetTop, bottom: li.offsetTop + li.offsetHeight, W, H: el.clientHeight }
}
function onMove(e, k) { locate(k, e.clientX); active.value = k }
function onKey(e) {
  if (empty.value) return
  const cur = active.value
  const go = { ArrowDown: cur == null ? 0 : cur + 1, ArrowUp: cur == null ? n.value - 1 : cur - 1, Home: 0, End: n.value - 1 }[e.key]
  if (go != null) { e.preventDefault(); const k = Math.max(0, Math.min(n.value - 1, go)); locate(k); active.value = k }
  else if (e.key === 'Escape') active.value = null
}
watch(active, () => nextTick(() => { if (tip.value) box.value = { w: tip.value.offsetWidth, h: tip.value.offsetHeight } }), { flush: 'post' })
watch(() => rows.value.map((r) => r.i).join(), () => { active.value = null })
const act = computed(() => (active.value == null || empty.value ? null : drawn.value[active.value] || null))
/** Under the row, or above it when there is no room below. */
const tipStyle = computed(() => {
  const s = spot.value, b = box.value
  const below = s.bottom + 4 + b.h <= s.H || s.top - 4 - b.h < 0
  return { left: tipLeft(s.x, b.w, s.W) + 'px', top: (below ? s.bottom + 4 : s.top - 4 - b.h) + 'px' }
})
const aria = computed(() => {
  if (props.label) return props.label
  if (empty.value) return props.emptyText
  const count = (k) => rows.value.filter((r) => r.kind === k).length
  return `Variance chart of ${n.value} rows: ${count('over')} ${props.overLabel.toLowerCase()}, ${count('under')} ${props.underLabel.toLowerCase()}. Use the up and down arrow keys to read each row.`
})
</script>
<template>
  <div ref="root" class="@container relative w-full min-w-0 rounded-md outline-none focus-visible:focus-ring" :style="{ '--lw': labelWidth + 'px' }"
    role="group" :aria-label="aria" :tabindex="empty ? undefined : 0" @keydown="onKey" @blur="active = null">
    <p v-if="empty" class="rounded-lg bg-surface-2 px-3 py-6 text-center text-[13px] text-ink-4">{{ emptyText }}</p>
    <div v-else aria-hidden="true">
      <!-- Which side is which: the two names double as the key for the two colours. -->
      <div :class="GRID">
        <span class="@max-md:hidden" />
        <div class="flex items-center justify-between gap-3 pb-1.5 text-[12px] leading-4 text-ink-3">
          <span data-side="under" class="inline-flex min-w-0 items-center gap-1.5"><i :class="['size-2.5 shrink-0 rounded-[3px]', side.under.bg]" /><span class="truncate">{{ underLabel }}</span></span>
          <span data-side="over" class="inline-flex min-w-0 items-center gap-1.5"><span class="truncate">{{ overLabel }}</span><i :class="['size-2.5 shrink-0 rounded-[3px]', side.over.bg]" /></span>
        </div>
      </div>
      <ol @pointerleave="active = null">
        <li v-for="(r, k) in drawn" :key="r.i" :data-row="k" :data-kind="r.kind" :class="[GRID, 'items-center rounded-md', active === k && 'bg-surface-2 dark:bg-surface-3']"
          @pointermove="onMove($event, k)" @pointerdown="onMove($event, k)">
          <span class="min-w-0 truncate text-[13px] font-medium leading-5 text-ink-2 @max-md:pt-1.5" :title="r.label">{{ r.label }}</span>
          <div class="relative h-8" :style="lane">
            <i v-for="t in ticks" :key="t" :class="['absolute inset-y-0 w-px -translate-x-1/2', t === 0 ? 'bg-line-strong' : 'bg-line']" :style="{ left: at(t) + '%' }" />
            <!-- At most 16px thick: rounded at the data end, square on the centre line. -->
            <i v-if="r.w" data-bar :class="['absolute top-1/2 h-4 min-w-[2px] -translate-y-1/2', r.v > 0 ? 'left-1/2 rounded-r' : 'right-1/2 rounded-l', r.c.bg]" :style="{ width: r.w + '%' }" />
            <span data-value :class="['num absolute top-1/2 -translate-y-1/2 whitespace-nowrap text-[12px] font-semibold leading-4', r.kind === 'none' ? 'text-ink-4' : r.kind === 'even' ? 'text-ink-3' : 'text-ink']" :style="r.textAt">{{ r.text }}</span>
          </div>
        </li>
      </ol>
      <div :class="GRID">
        <span class="@max-md:hidden" />
        <div class="relative mt-1 h-4" :style="lane">
          <span v-for="(t, k) in ticks" :key="t" :class="['num absolute top-0 -translate-x-1/2 whitespace-nowrap text-[11px] leading-4 text-ink-4', t !== 0 && k !== 0 && k !== ticks.length - 1 && '@max-md:hidden']" :style="{ left: at(t) + '%' }">{{ signed(t, tk) }}</span>
        </div>
      </div>
    </div>
    <div v-if="act" ref="tip" data-tip :class="TIP" :style="tipStyle">
      <div class="mb-1 font-semibold text-ink">{{ act.label }}</div>
      <template v-if="act.pair">
        <div class="flex items-center gap-2 py-px"><span class="min-w-0 flex-1 truncate text-ink-3">{{ actualLabel }}</span><b class="num font-semibold text-ink">{{ val(act.actual) }}</b></div>
        <div class="flex items-center gap-2 py-px"><span class="min-w-0 flex-1 truncate text-ink-3">{{ budgetLabel }}</span><b class="num font-semibold text-ink">{{ val(act.budget) }}</b></div>
      </template>
      <div :class="['flex items-center gap-2 py-px', act.pair && 'mt-1 border-t border-line pt-1']">
        <i :class="['size-2 shrink-0 rounded-[2px]', act.c ? act.c.bg : 'bg-ink-4']" />
        <span class="min-w-0 flex-1 truncate text-ink-3">{{ word(act) }}</span>
        <b v-if="act.v != null" class="num font-semibold text-ink">{{ act.text }}</b>
      </div>
      <div v-if="act.share != null && act.v" class="num text-right text-ink-3">{{ shareText(act.share) }} of {{ budgetLabel.toLowerCase() }}</div>
    </div>
    <table class="sr-only">
      <caption>{{ label || 'Chart data' }}</caption>
      <thead><tr><th scope="col">Item</th><template v-if="hasPair"><th scope="col">{{ actualLabel }}</th><th scope="col">{{ budgetLabel }}</th></template><th scope="col">Variance</th><th scope="col">Reading</th></tr></thead>
      <tbody>
        <tr v-for="r in drawn" :key="r.i"><th scope="row">{{ r.label }}</th><template v-if="hasPair"><td>{{ val(r.actual) }}</td><td>{{ val(r.budget) }}</td></template><td>{{ r.text }}</td><td>{{ word(r) }}</td></tr>
      </tbody>
    </table>
  </div>
</template>
