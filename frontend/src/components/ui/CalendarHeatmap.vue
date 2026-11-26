<script setup>
/**
 * Activity per day across months: one small square per day, weeks as columns, darker meaning more.
 * <CalendarHeatmap :data="{ '2026-10-05': 3, '2026-10-06': 4 }" unit="quotes sent" unit-one="quote sent" @select="open" />
 * data: { 'YYYY-MM-DD': value } or [{ date, value }] (values for the same day add up). Days without a value are empty squares.
 * start / end: the first and last day shown, as ISO text or a Date. Default: the 12 months up to today (TODAY in lib/dates).
 * week-start: monday (default) or sunday, the top row of the grid.
 * Shading runs in five steps of the brand colour from 0 to `max` (the largest value by default); max fixes the scale so two calendars compare.
 * unit: words after the number in the read-out, "Tue 6 Oct 2026: 4 quotes sent"; unit-one is the form for exactly 1. format: (n) => string for the number.
 * Hover a day, or tab into the grid and use the arrow keys: up and down move a day, left and right a week, Page Up and Page Down four weeks,
 * Home and End jump to the first and last day. A click, Enter or Space emits `select` with { date, value }.
 * selected: ISO date of a day to ring, for the day whose detail is open. legend: the Less to More key (default on).
 * cell-size: px of one square. When the range does not fit the box, the squares shrink, down to 10px; past that (a phone) the grid scrolls
 * sideways inside its own box and starts at the latest week. Screen readers also get a table of totals by month.
 */
import { computed, getCurrentInstance, nextTick, onMounted, ref, watch } from 'vue'
import { TIP, useWidth } from '@/lib/charts'
import { DOW, MONTHS, MONTHS_LONG, TODAY, addDays, fmt as fmtDate, fmtLong, parseAny, toISO } from '@/lib/dates'
const props = defineProps({
  data: { type: [Object, Array], required: true },
  start: [String, Date],
  end: [String, Date],
  weekStart: { type: String, default: 'monday' },
  max: Number,
  unit: { type: String, default: '' },
  unitOne: { type: String, default: '' },
  format: Function,
  selected: String,
  cellSize: { type: Number, default: 12 },
  legend: { type: Boolean, default: true },
  label: String,
})
const emit = defineEmits(['select'])
const inst = getCurrentInstance()
const canSelect = () => !!inst?.vnode?.props?.onSelect
const GAP = 3, LABEL_W = 30, MONTH_H = 18, PAD = 3, MIN_CELL = 10, MAX_DAYS = 1830
const { el, width: W } = useWidth()
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const dayOf = (v) => { const d = parseAny(v); return d && !Number.isNaN(d.getTime()) ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }

const values = computed(() => {
  const m = new Map()
  const add = (k, v) => { const d = dayOf(k), n = Number(v); if (d && Number.isFinite(n) && n > 0) { const iso = toISO(d); m.set(iso, (m.get(iso) || 0) + n) } }
  if (Array.isArray(props.data)) props.data.forEach((r) => r && add(r.date, r.value))
  else if (props.data) Object.entries(props.data).forEach(([k, v]) => add(k, v))
  return m
})
const last = computed(() => dayOf(props.end) || TODAY)
const first = computed(() => {
  const e = last.value, s = dayOf(props.start)
  if (!s || s > e) return new Date(e.getFullYear() - 1, e.getMonth(), e.getDate() + 1)
  const floor = addDays(e, -MAX_DAYS)
  return s < floor ? floor : s
})
const offset = computed(() => (/^sun/i.test(props.weekStart) ? 0 : 1)) // JS day number of the top row
const rowOf = (d) => (d.getDay() - offset.value + 7) % 7
const days = computed(() => {
  const out = [], lead = rowOf(first.value)
  for (let d = first.value, k = 0; d <= last.value; d = addDays(d, 1), k++) {
    const iso = toISO(d)
    out.push({ k, d, iso, v: values.value.get(iso) || 0, row: (k + lead) % 7, col: Math.floor((k + lead) / 7) })
  }
  return out
})
const cols = computed(() => (days.value.length ? days.value[days.value.length - 1].col + 1 : 0))
/** One square: cell-size, or smaller (down to 10px) when that is what it takes to show the whole range without scrolling. */
const cell = computed(() => {
  const fit = Math.floor((W.value - LABEL_W - 2 * PAD + GAP) / Math.max(1, cols.value)) - GAP
  return Math.max(Math.min(props.cellSize, MIN_CELL), Math.min(props.cellSize, fit))
})
const pitch = computed(() => cell.value + GAP)
const weeks = computed(() => { const out = []; for (const c of days.value) (out[c.col] ||= { col: c.col, days: [] }).days.push(c); return out })

/* ---- shading: the five brand steps Heatmap uses ---- */
const top = computed(() => props.max ?? Math.max(0, ...days.value.map((c) => c.v)))
const MIX = [0, 12, 28, 45, 64, 100]
const level = (v) => (!v || !(top.value > 0) ? 0 : Math.max(1, Math.min(5, Math.ceil((v / top.value) * 5 - 1e-9))))
const paint = (lv) => (lv ? { backgroundColor: `color-mix(in oklab, var(--color-brand-500) ${MIX[lv]}%, var(--color-surface))` } : null)
const stepLabel = (i) => `${fmt(Math.round(((i - 1) / 5) * top.value * 10) / 10)} to ${fmt(Math.round((i / 5) * top.value * 10) / 10)}`
const amount = (v) => (!props.unit ? fmt(v) : !v ? `No ${props.unit}` : `${fmt(v)} ${v === 1 && props.unitOne ? props.unitOne : props.unit}`)
const say = (c) => `${fmtLong(c.d)}: ${amount(c.v)}`

/* ---- labels ---- */
const dayLabel = (r) => { const name = DOW[(r + offset.value + 6) % 7]; return name === 'Mon' || name === 'Wed' || name === 'Fri' ? name : '' }
const gridW = computed(() => Math.max(0, cols.value * pitch.value - GAP))
const monthLabels = computed(() => {
  const out = [], years = first.value.getFullYear() !== last.value.getFullYear()
  let prev = -1
  for (const c of days.value) {
    const key = c.d.getFullYear() * 12 + c.d.getMonth()
    if (key === prev) continue
    prev = key
    const short = MONTHS[c.d.getMonth()]
    // Across a new year, the first month and each January carry the year.
    out.push({ key, col: c.col, short, text: years && (!out.length || c.d.getMonth() === 0) ? `${short} ${c.d.getFullYear()}` : short })
  }
  const wide = (t) => t.length * 5.8 + 4 // rough width at 11px
  // A label that would run into the next one loses its year, then goes (the part-month at the start).
  return out.map((m, i) => {
    const room = ((out[i + 1]?.col ?? Infinity) - m.col) * pitch.value
    const text = room >= wide(m.text) ? m.text : room >= wide(m.short) ? m.short : ''
    return text ? { key: m.key, text, left: Math.max(0, Math.min(m.col * pitch.value, gridW.value - wide(text))) } : null
  }).filter(Boolean)
})

/* ---- hover, focus and keyboard ---- */
const scroller = ref(null)
const grid = ref(null)
const tip = ref(null)
const tipBox = ref({ w: 190, h: 34 })
const sl = ref(0) // the scroller's scrollLeft, for placing the read-out
const hover = ref(null)
const focused = ref(null)
const cursor = ref(null) // the one day that is a tab stop
const cursorK = computed(() => {
  const n = days.value.length
  if (cursor.value != null && cursor.value < n) return cursor.value
  const sel = props.selected ? days.value.findIndex((c) => c.iso === props.selected) : -1
  return sel >= 0 ? sel : n - 1
})
const act = computed(() => { const k = hover.value ?? focused.value; return k == null ? null : days.value[k] || null })
const cellOf = (e) => { const t = e.target?.closest?.('[data-k]'); return t ? days.value[+t.dataset.k] || null : null }
const pick = (c) => emit('select', { date: c.iso, value: c.v })
/** The gaps between squares keep the last day, so the read-out does not flicker as the pointer crosses them. */
function onOver(e) { const c = cellOf(e); if (c) hover.value = c.k }
function onClick(e) { const c = cellOf(e); if (c) pick(c) }
let pinned = true // still showing the latest week
function toEnd() { const s = scroller.value; if (s) { s.scrollLeft = s.scrollWidth; sl.value = s.scrollLeft } }
function onScroll() { const s = scroller.value; sl.value = s.scrollLeft; pinned = s.scrollLeft + s.clientWidth >= s.scrollWidth - 2 }
/** Bring a day into the visible part of the scroller, clear of the weekday labels that stay put. */
function reveal(c) {
  const s = scroller.value
  if (!s || !c) return
  const left = PAD + c.col * pitch.value, right = PAD + LABEL_W + c.col * pitch.value + cell.value
  if (left - 4 < s.scrollLeft) s.scrollLeft = Math.max(0, left - 4)
  else if (right + 4 > s.scrollLeft + s.clientWidth) s.scrollLeft = right + 4 - s.clientWidth
}
function go(k) {
  cursor.value = k
  nextTick(() => { const t = grid.value?.querySelector(`[data-k="${k}"]`); if (t) { t.focus({ preventScroll: true }); reveal(days.value[k]) } })
}
function onKey(e) {
  const c = cellOf(e)
  if (!c) return
  const end = days.value.length - 1
  const to = { ArrowUp: c.k - 1, ArrowDown: c.k + 1, ArrowLeft: c.k - 7, ArrowRight: c.k + 7, PageUp: c.k - 28, PageDown: c.k + 28, Home: 0, End: end }[e.key]
  if (to != null) { e.preventDefault(); go(Math.max(0, Math.min(end, to))) }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(c) }
  else if (e.key === 'Escape') { focused.value = null; hover.value = null }
}
function onFocusIn(e) {
  const c = cellOf(e)
  if (!c) return
  cursor.value = c.k
  // A mouse click also focuses the day; only keyboard focus keeps the read-out up after the pointer leaves.
  focused.value = e.target.matches(':focus-visible') ? c.k : null
}
onMounted(() => nextTick(toEnd))
watch(W, () => { if (pinned) nextTick(toEnd) })
watch(() => `${toISO(first.value)}|${toISO(last.value)}|${offset.value}`, () => { cursor.value = null; hover.value = null; focused.value = null; pinned = true; nextTick(toEnd) })
watch(act, () => nextTick(() => { if (tip.value) tipBox.value = { w: tip.value.offsetWidth, h: tip.value.offsetHeight } }), { flush: 'post' })
const tipStyle = computed(() => {
  const c = act.value
  if (!c) return {}
  const { w, h } = tipBox.value
  const cx = PAD + LABEL_W + c.col * pitch.value + cell.value / 2 - sl.value
  const y = PAD + MONTH_H + c.row * pitch.value
  // Above the day when there is room, else below it; never past the sides of the box.
  return { left: Math.max(0, Math.min(cx - w / 2, W.value - w)) + 'px', top: (y - h - 6 >= 0 ? y - h - 6 : y + cell.value + 6) + 'px' }
})

/* ---- the same numbers as a table, by month ---- */
const months = computed(() => {
  const out = []
  for (const c of days.value) {
    const key = c.iso.slice(0, 7)
    let m = out[out.length - 1]
    if (!m || m.key !== key) out.push((m = { key, name: `${MONTHS_LONG[c.d.getMonth()]} ${c.d.getFullYear()}`, total: 0, active: 0, best: null }))
    m.total += c.v
    if (c.v > 0) { m.active++; if (!m.best || c.v > m.best.v) m.best = c }
  }
  return out
})
const title = computed(() => props.label || (props.unit ? props.unit.charAt(0).toUpperCase() + props.unit.slice(1) + ' by day' : 'Activity by day'))
const aria = computed(() => `${title.value}, ${fmtDate(first.value)} to ${fmtDate(last.value)}. Use the arrow keys to move between days.`)
const box = computed(() => ({ width: cell.value + 'px', height: cell.value + 'px' }))
</script>
<template>
  <div ref="el" class="relative w-full min-w-0">
    <div ref="scroller" class="relative overflow-x-auto scrollbar-thin" @scroll.passive="onScroll">
      <div class="flex w-max" :style="{ padding: PAD + 'px' }">
        <!-- weekday labels: they stay in place while the weeks scroll -->
        <div class="sticky left-0 z-[1] shrink-0 bg-surface text-[11px] leading-none text-ink-3" :style="{ width: LABEL_W + 'px', paddingTop: MONTH_H + 'px' }" aria-hidden="true">
          <div class="grid" :style="{ gridTemplateRows: `repeat(7, ${cell}px)`, rowGap: GAP + 'px' }">
            <span v-for="r in 7" :key="r" class="flex items-center">{{ dayLabel(r - 1) }}</span>
          </div>
        </div>
        <div>
          <div class="relative text-[11px] leading-none text-ink-3" :style="{ height: MONTH_H + 'px', width: gridW + 'px' }" aria-hidden="true">
            <span v-for="m in monthLabels" :key="m.key" data-month class="absolute top-0.5 whitespace-nowrap" :style="{ left: m.left + 'px' }">{{ m.text }}</span>
          </div>
          <div ref="grid" role="grid" :aria-label="aria" class="grid" :style="{ gridTemplateRows: `repeat(7, ${cell}px)`, gridAutoColumns: cell + 'px', gap: GAP + 'px' }"
            @pointerover="onOver" @pointerleave="hover = null" @focusin="onFocusIn" @focusout="focused = null" @keydown="onKey" @click="onClick">
            <div v-for="w in weeks" :key="w.col" role="row" class="contents">
              <div v-for="c in w.days" :key="c.iso" role="gridcell" :data-k="c.k" :data-date="c.iso" :data-level="level(c.v)" :tabindex="c.k === cursorK ? 0 : -1" :aria-label="say(c)" :aria-selected="selected ? c.iso === selected : undefined"
                :style="{ gridRow: c.row + 1, gridColumn: c.col + 1, ...paint(level(c.v)) }"
                :class="['rounded-[3px] outline-none', level(c.v) ? '' : 'border border-line bg-surface-2', canSelect() && 'cursor-pointer', (act?.k === c.k || c.iso === selected) && 'shadow-[0_0_0_2px_var(--color-ink)]']" />
            </div>
          </div>
        </div>
      </div>
    </div>
    <div v-if="act" ref="tip" data-tip :class="[TIP, 'w-max']" :style="tipStyle"><span class="text-ink-3">{{ fmtLong(act.d) }}:</span> <b class="font-semibold text-ink">{{ amount(act.v) }}</b></div>
    <div v-if="legend && top > 0" class="mt-2 flex items-center gap-1.5 text-[12px] text-ink-3" :style="{ paddingLeft: PAD + LABEL_W + 'px' }" aria-hidden="true">
      <span>Less</span>
      <span class="inline-flex" :style="{ gap: GAP + 'px' }">
        <i class="block rounded-[3px] border border-line bg-surface-2" :style="box" title="None" />
        <i v-for="i in 5" :key="i" class="block rounded-[3px]" :style="{ ...box, ...paint(i) }" :title="stepLabel(i)" />
      </span>
      <span>More</span>
    </div>
    <table class="sr-only">
      <caption>{{ title }}: totals by month, {{ fmtDate(first) }} to {{ fmtDate(last) }}</caption>
      <thead><tr><th scope="col">Month</th><th scope="col">Total{{ unit ? ' ' + unit : '' }}</th><th scope="col">Days with any</th><th scope="col">Busiest day</th></tr></thead>
      <tbody><tr v-for="m in months" :key="m.key"><th scope="row">{{ m.name }}</th><td>{{ fmt(m.total) }}</td><td>{{ m.active }}</td><td>{{ m.best ? say(m.best) : '-' }}</td></tr></tbody>
    </table>
  </div>
</template>
