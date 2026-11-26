<script setup>
/**
 * Time-grid calendar: a week, a work week or one day by the hour, for crew schedules, meetings and bookings. MonthCalendar is the month view.
 * <WeekCalendar v-model:view="view" v-model:date="date" :events="events" @create="add" @change="move" @event-click="open" />
 * v-model:view: week (default) | work-week | day. v-model:date: an ISO date, any day in the period shown (default today). views: what the switch offers.
 * events: [{ id, title, start, end, allDay?, tone?, sub?, to?, locked? }]. start and end are local ISO date-times ('2026-10-06T09:30').
 *   A date without a time, allDay: true, or anything lasting a day or more sits in the all-day row.
 *   tone: teal (default) | blue | violet | amber | red | green | orange | gray. to: a route opened on click. locked: this one cannot be moved.
 * The parent owns the events. The calendar only asks:
 *   create { start, end } after a click on empty time (`duration` minutes long, default 60) or a drag over it; in the all-day row { start, end, allDay: true } with ISO dates.
 *   change { id, start, end, event } after an event is dragged to another time or day, or its bottom edge is dragged to change its length.
 *   event-click (event) on a click or Enter. Times snap to `snap` minutes (default 30). readonly turns creating and moving off.
 * day-start / day-end: the hours shown (7 and 19). The grid grows to fit an event outside them, so nothing is ever hidden.
 * height: the grid scrolls inside this (px or any CSS length) under a sticky day header and beside a sticky time column. hour-height: px per hour (48).
 * scroll-to: the hour at the top when it first shows (7). now: an ISO date-time to use as "now" instead of the clock; it sets today and the red line.
 * Under 520px of container width a week becomes a strip that scrolls sideways, starting at today, instead of seven squashed columns.
 * Keys. On the grid: the arrow keys choose a time (they run on into the next week), Home and End jump to the ends of the day, Enter adds an event there.
 *   On an event: Enter opens it, Alt + arrows move it by `snap` or by a day, Alt + Shift + Up / Down change its length.
 * Touch: tap empty time to create, press and hold an event to drag it. Slots: #event="{ event, time, compact }" inside a timed event, #toolbar before the view switch.
 * toolbar (default true): false hides the bar when the page has its own. label: the accessible name.
 */
import { computed, getCurrentInstance, nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import BtnGroup from './BtnGroup.vue'
import Icon from './Icon.vue'
import Segmented from './Segmented.vue'
import { useWidth } from '@/lib/charts'
import { currentZoom } from '@/lib/display'
import { DOW, TODAY, addDays, fmtLong, fmtRange, isWeekend, parseAny, sameDay, startOfWeek, toISO } from '@/lib/dates'
const props = defineProps({
  events: { type: Array, default: () => [] },
  views: { type: Array, default: () => ['day', 'work-week', 'week'] },
  dayStart: { type: Number, default: 7 },
  dayEnd: { type: Number, default: 19 },
  snap: { type: Number, default: 30 },
  duration: { type: Number, default: 60 },
  height: { type: [Number, String], default: 520 },
  hourHeight: { type: Number, default: 48 },
  scrollTo: { type: Number, default: 7 },
  now: String,
  readonly: Boolean,
  toolbar: { type: Boolean, default: true },
  label: { type: String, default: 'Calendar' },
})
const view = defineModel('view', { type: String, default: 'week' })
const date = defineModel('date', { type: String })
const emit = defineEmits(['event-click', 'create', 'change'])
const router = getCurrentInstance()?.proxy?.$router
const uid = 'wk-' + useId()
const { el: root, width } = useWidth(720)
const scroller = ref(null), head = ref(null), daysEl = ref(null)
const headH = ref(0) // height of the sticky header: what scrolls into view has to clear it
let headRO = null

/* ---- time helpers: everything is a local Date, or minutes from midnight ---- */
const DAY = 86400000
const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi))
const day0 = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate())
const minsOf = (d) => d.getHours() * 60 + d.getMinutes()
const at = (d, min) => new Date(d.getFullYear(), d.getMonth(), d.getDate(), 0, min)
const shift = (d, days, mins) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + days, d.getHours(), d.getMinutes() + mins)
const pad = (n) => String(n).padStart(2, '0')
const iso = (d) => `${toISO(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}`
const hasTime = (v) => v instanceof Date || /T\d{2}:\d{2}/.test(String(v ?? ''))
const hm = (min) => { const h = Math.floor(min / 60) % 24, m = Math.round(min % 60); return `${h % 12 || 12}${m ? ':' + pad(m) : ''} ${h < 12 ? 'am' : 'pm'}` }
const period = (s, e) => { const a = hm(s), b = hm(e); return a.slice(-2) === b.slice(-2) ? `${a.slice(0, -3)} - ${b}` : `${a} - ${b}` }

// "Now": the `now` prop, or the prototype's today at the time on the clock.
const tick = ref(Date.now())
let clockTimer = null
const nowAt = computed(() => {
  const given = props.now && parseAny(props.now)
  if (given) return given
  const t = new Date(tick.value)
  return new Date(TODAY.getFullYear(), TODAY.getMonth(), TODAY.getDate(), t.getHours(), t.getMinutes())
})
const today = computed(() => day0(nowAt.value))
const isToday = (d) => sameDay(d, today.value)

/* ---- the period shown ---- */
const VIEWS = { day: 'Day', 'work-week': 'Work week', week: 'Week' }
const mode = computed(() => (view.value in VIEWS ? view.value : 'week'))
const viewItems = computed(() => props.views.filter((v) => v in VIEWS).map((v) => ({ key: v, label: VIEWS[v] })))
const cur = computed(() => day0(parseAny(date.value) || today.value))
const days = computed(() => (mode.value === 'day' ? [cur.value] : Array.from({ length: mode.value === 'work-week' ? 5 : 7 }, (_, i) => addDays(startOfWeek(cur.value), i))))
const title = computed(() => (days.value.length === 1 ? fmtLong(days.value[0]) : fmtRange(days.value[0], days.value[days.value.length - 1])))
const unit = computed(() => (mode.value === 'day' ? 'day' : 'week'))
const idx = (d) => Math.round((day0(d) - days.value[0]) / DAY)
const go = (dir) => { date.value = toISO(addDays(cur.value, dir * (mode.value === 'day' ? 1 : 7))) }
const goToday = () => { date.value = toISO(today.value) }
const canOpenDay = computed(() => mode.value !== 'day' && props.views.includes('day'))
function openDay(d) { date.value = toISO(d); view.value = 'day' }

/* ---- events: n = { ev, id, a, b, dated, row }. row: drawn in the all-day row ---- */
function norm(ev) {
  const a = parseAny(ev.start)
  if (!a) return null
  const dated = !hasTime(ev.start), whole = !!ev.allDay || dated
  let b = parseAny(ev.end)
  if (!b || b < a) b = whole ? a : shift(a, 0, props.duration)
  return { ev, id: ev.id, a, b, dated, row: whole || b - a >= DAY }
}
const list = computed(() => (props.events || []).map(norm).filter(Boolean))
const movable = (n) => !props.readonly && !n.ev.locked
// Last day an all-day event covers. A timed end at midnight is the end of the day before.
const lastDay = (n) => (!n.dated && n.b > n.a && minsOf(n.b) === 0 ? addDays(day0(n.b), -1) : day0(n.b))
function bar(n) {
  const N = days.value.length, first = idx(n.a), last = idx(lastDay(n))
  return last < 0 || first > N - 1 ? null : { n, from: Math.max(first, 0), to: Math.min(last, N - 1), before: first < 0, after: last > N - 1 }
}
const bars = computed(() => {
  const items = list.value.filter((n) => n.row).map(bar).filter(Boolean).sort((x, y) => x.from - y.from || y.to - x.to)
  const ends = []
  for (const b of items) { let k = ends.findIndex((t) => t < b.from); if (k < 0) k = ends.length; ends[k] = b.to; b.lane = k }
  return items
})
/** The piece of a timed event on each visible day: { n, day, s, e } in minutes from that day's midnight. tail: the event ends in this piece. */
function segs(n) {
  const out = []
  days.value.forEach((d, i) => {
    const next = addDays(d, 1)
    if (n.a >= next || (n.b <= d && !sameDay(n.a, d))) return
    const s = n.a < d ? 0 : minsOf(n.a)
    out.push({ n, day: i, s, e: n.b >= next ? 1440 : Math.max(minsOf(n.b), s), tail: n.b <= next })
  })
  return out
}
const timed = computed(() => list.value.filter((n) => !n.row).flatMap(segs))
// The hours drawn: day-start to day-end, widened to whole hours around any event outside them.
const range = computed(() => {
  let S = clamp(Math.floor(props.dayStart), 0, 23) * 60, E = clamp(Math.ceil(props.dayEnd), 1, 24) * 60
  if (E <= S) E = S + 60
  for (const g of timed.value) { S = Math.min(S, Math.floor(g.s / 60) * 60); E = Math.max(E, Math.min(1440, Math.ceil(Math.max(g.e, g.s + 1) / 60) * 60)) }
  return { S, E, T: E - S }
})
const pct = (m) => ((m - range.value.S) / range.value.T) * 100
const hours = computed(() => { const out = []; for (let m = range.value.S; m < range.value.E; m += 60) out.push(m); return out })
const lines = computed(() => hours.value.flatMap((m) => [m > range.value.S && { m }, props.hourHeight >= 40 && { m: m + 30, half: true }]).filter(Boolean))
/** Events that overlap share the column side by side: each gets a slot (col of cols) and spreads over free slots to its right (w). */
function arrange(items) {
  items.sort((x, y) => x.s - y.s || y.le - x.le)
  let group = [], ends = [], end = -1
  const flush = () => {
    for (const g of group) {
      let w = 1
      while (g.col + w < ends.length && !group.some((o) => o.col === g.col + w && o.s < g.le && g.s < o.le)) w++
      g.cols = ends.length; g.w = w
    }
    group = []; ends = []; end = -1
  }
  for (const g of items) {
    if (group.length && g.s >= end) flush()
    let c = ends.findIndex((t) => t <= g.s)
    if (c < 0) c = ends.length
    ends[c] = g.le; g.col = c; group.push(g); end = Math.max(end, g.le)
  }
  flush()
  return items
}
// A short event is still drawn 20px tall (le: the end used for layout), so its title can be read and clicked.
const columns = computed(() => {
  const min = (20 / props.hourHeight) * 60, { E } = range.value
  return days.value.map((_, i) => arrange(timed.value.filter((g) => g.day === i).map((g) => {
    const s = Math.min(g.s, E - min), le = Math.max(g.e, s + min)
    return { ...g, top: s, le, px: ((le - s) / 60) * props.hourHeight }
  })))
})
const box = (g) => ({ top: pct(g.top) + '%', height: `calc(${((g.le - g.top) / range.value.T) * 100}% - 1px)`, left: (g.col / g.cols) * 100 + '%', width: `calc(${(g.w / g.cols) * 100}% - 2px)` })
const nowMin = computed(() => minsOf(nowAt.value))
const showNow = computed(() => nowMin.value >= range.value.S && nowMin.value <= range.value.E)

/* ---- narrow containers: a strip that scrolls sideways ---- */
const strip = computed(() => width.value < 520 && days.value.length > 3)
const timeW = computed(() => (width.value < 520 ? 44 : 56))
const cols = computed(() => `${timeW.value}px repeat(${days.value.length}, minmax(0, 1fr))`)
const dayCols = computed(() => `repeat(${days.value.length}, minmax(0, 1fr))`)
function showDay() {
  const el = scroller.value
  if (!el || !strip.value || !daysEl.value) return
  const N = days.value.length, t = idx(today.value), i = t >= 0 && t < N ? t : clamp(idx(cur.value), 0, N - 1)
  el.scrollLeft = Math.max(0, i * (daysEl.value.offsetWidth / N) - 8)
}
watch([strip, mode, () => +days.value[0]], () => nextTick(showDay), { flush: 'post' })
onMounted(() => {
  clockTimer = setInterval(() => { tick.value = Date.now() }, 30000)
  const measure = () => { headH.value = head.value?.offsetHeight || 0 }
  measure()
  if (typeof ResizeObserver !== 'undefined' && head.value) { headRO = new ResizeObserver(measure); headRO.observe(head.value) }
  nextTick(() => { showDay(); scrollToTime(props.scrollTo) })
})
// 8px short of the hour, so its label is not cut in half by the sticky header.
function scrollToTime(hour) { if (scroller.value) scroller.value.scrollTop = Math.max(0, ((hour * 60 - range.value.S) / 60) * props.hourHeight - 8) }

/* ---- activating and changing ---- */
const live = ref('')
const say = (msg) => { live.value = msg }
function activate(n, e) {
  emit('event-click', n.ev, e)
  if (n.ev.to && router) router.push(n.ev.to)
}
function focusEvent(id) {
  const el = [...(root.value?.querySelectorAll('[data-ev]') || [])].find((x) => x.dataset.ev === String(id))
  el?.focus()
}
/** Ask the parent to move an event. The times keep the form they came in: dates for a dated event, date-times otherwise. */
function change(n, a, b) {
  if (+a === +n.a && +b === +n.b) return false
  const f = n.dated ? toISO : iso
  emit('change', { id: n.id, start: f(a), end: f(b), event: n.ev })
  // A move to another day re-creates the element, which drops focus: give it back once the parent has moved the event.
  nextTick(() => { const act = document.activeElement; if (!act || act === document.body || root.value?.contains(act)) focusEvent(n.id) })
  return true
}
function createAt(day, min) {
  const { S, E } = range.value, s = clamp(Math.floor(min / props.snap) * props.snap, S, E - props.snap), d = days.value[day]
  emit('create', { start: iso(at(d, s)), end: iso(at(d, Math.min(s + props.duration, E))) })
}

/* ---- pointer: create, move and resize. Positions are fractions of the grid's own box, so they hold at any UI zoom and scroll position ---- */
let ptr = null, quiet = false
const drag = ref(null) // { kind, id, lane, n } where n is the event as it would be if dropped now
const ghost = computed(() => (!drag.value ? null : drag.value.n.row ? { bar: bar(drag.value.n) } : { segs: segs(drag.value.n) }))
function pos(p) {
  const r = daysEl.value.getBoundingClientRect(), N = days.value.length
  return { day: clamp(Math.floor(((p.x - r.left) / r.width) * N), 0, N - 1), min: range.value.S + clamp((p.y - r.top) / r.height, 0, 1) * range.value.T }
}
function begin(e, kind, more) {
  end()
  const touch = e.pointerType === 'touch'
  ptr = { kind, id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, moved: false, touch, armed: !touch, hold: 0, raf: 0, ...more }
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
  window.addEventListener('pointercancel', end)
  window.addEventListener('keydown', onEsc, true)
  if (touch) {
    // A finger scrolls the grid. Holding still on an event for a moment picks it up instead; from then on the page must not scroll.
    window.addEventListener('touchmove', onTouch, { passive: false })
    if (kind === 'move') ptr.hold = setTimeout(arm, 400)
  }
  ptr.raf = requestAnimationFrame(edge)
}
function end() {
  if (!ptr) return
  clearTimeout(ptr.hold); cancelAnimationFrame(ptr.raf)
  window.removeEventListener('pointermove', onMove)
  window.removeEventListener('pointerup', onUp)
  window.removeEventListener('pointercancel', end)
  window.removeEventListener('keydown', onEsc, true)
  window.removeEventListener('touchmove', onTouch)
  ptr = null; drag.value = null
}
function arm() { if (!ptr) return; ptr.armed = ptr.moved = true; track(); navigator.vibrate?.(8) }
function onTouch(e) { if (ptr?.armed && e.cancelable) e.preventDefault() }
function onEsc(e) { if (e.key === 'Escape' && ptr) { e.preventDefault(); e.stopPropagation(); end() } }
function onMenu(e) { if (ptr?.touch) e.preventDefault() }
function onMove(e) {
  const p = ptr
  if (!p || e.pointerId !== p.id) return
  p.x = e.clientX; p.y = e.clientY
  if (!p.moved) {
    if (Math.hypot(p.x - p.x0, p.y - p.y0) / currentZoom() < 4) return
    if (!p.armed) return end() // a finger that moves before the hold is scrolling
    if (p.kind === 'press') return
    p.moved = true
  }
  track()
}
function track() {
  const p = ptr
  if (!p || !daysEl.value) return
  const q = pos(p), { S, E } = range.value, snap = props.snap
  if (p.kind === 'create') {
    if (p.row) drag.value = { kind: 'create', n: { ev: {}, a: days.value[Math.min(p.d0, q.day)], b: days.value[Math.max(p.d0, q.day)], dated: true, row: true } }
    else {
      const m0 = Math.floor(p.m0 / snap) * snap, m1 = clamp(Math.floor(q.min / snap) * snap, S, E - snap), d = days.value[p.d0]
      drag.value = { kind: 'create', n: { ev: {}, a: at(d, Math.min(m0, m1)), b: at(d, Math.min(Math.max(m0, m1) + snap, E)), row: false } }
    }
    return
  }
  const n = p.g.n
  let a = n.a, b = n.b
  if (p.kind === 'resize') b = at(days.value[p.g.day], clamp(Math.round(q.min / snap) * snap, p.g.s + snap, E))
  else if (n.row) { a = shift(a, q.day - p.d0, 0); b = shift(b, q.day - p.d0, 0) }
  else {
    const len = p.g.e - p.g.s, s = clamp(Math.round((q.min - p.grab) / snap) * snap, S, Math.max(S, E - len))
    a = shift(a, q.day - p.d0, s - p.g.s); b = shift(b, q.day - p.d0, s - p.g.s)
  }
  drag.value = { kind: p.kind, id: n.id, lane: p.g.lane, n: { ...n, a, b } }
}
// Dragging near an edge of the scroll area scrolls it, so an event can be taken to an hour or a day that is out of view.
function edge() {
  const p = ptr, el = scroller.value
  if (!p || !el) return
  if (p.moved && drag.value && !drag.value.n.row) {
    const r = el.getBoundingClientRect(), z = currentZoom(), M = 36 * z, top = head.value?.getBoundingClientRect().bottom ?? r.top
    const dy = p.y < top + M ? -10 : p.y > r.bottom - M ? 10 : 0
    const dx = !strip.value ? 0 : p.x < r.left + timeW.value * z + M ? -10 : p.x > r.right - M ? 10 : 0
    if (dy || dx) { const t = el.scrollTop, l = el.scrollLeft; el.scrollTop += dy; el.scrollLeft += dx; if (el.scrollTop !== t || el.scrollLeft !== l) track() }
  }
  p.raf = requestAnimationFrame(edge)
}
function onUp(e) {
  const p = ptr, d = drag.value
  if (!p || e.pointerId !== p.id) return
  end()
  if (p.moved && d) {
    quiet = true; setTimeout(() => { quiet = false }, 50) // the click that ends a drag is not a click on the event
    if (d.kind !== 'create') change(p.g.n, d.n.a, d.n.b)
    else emit('create', d.n.row ? { start: toISO(d.n.a), end: toISO(d.n.b), allDay: true } : { start: iso(d.n.a), end: iso(d.n.b) })
  } else if (p.kind === 'create') {
    if (p.row) emit('create', { start: toISO(days.value[p.d0]), end: toISO(days.value[p.d0]), allDay: true })
    else createAt(p.d0, p.m0)
  }
}
function onGridDown(e) {
  if (props.readonly || e.button || e.target.closest('[data-ev]')) return
  const q = pos({ x: e.clientX, y: e.clientY })
  begin(e, 'create', { d0: q.day, m0: q.min })
}
function onRowDown(e) {
  if (props.readonly || e.button || e.target.closest('[data-ev]')) return
  begin(e, 'create', { row: true, d0: pos({ x: e.clientX, y: e.clientY }).day })
}
function onEvDown(e, g) {
  if (e.button) return
  const q = pos({ x: e.clientX, y: e.clientY })
  const kind = !movable(g.n) ? 'press' : !g.n.row && e.pointerType !== 'touch' && e.target.closest('[data-resize]') ? 'resize' : 'move'
  begin(e, kind, { g, d0: q.day, grab: q.min - (g.s || 0) })
}
function onEvClick(e, n) { if (!quiet) activate(n, e) }
// An event reached with the keyboard is brought out from under the sticky header and time column (the scroller's scroll-padding).
function onEvFocus(e) { if (e.target.matches(':focus-visible')) e.target.scrollIntoView({ block: 'nearest', inline: 'nearest' }) }

/* ---- keyboard ---- */
function onEvKey(e, n) {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (!e.repeat) activate(n, e); return }
  if (!e.altKey || !e.key.startsWith('Arrow') || !movable(n)) return
  e.preventDefault(); e.stopPropagation()
  const sign = e.key === 'ArrowUp' || e.key === 'ArrowLeft' ? -1 : 1, mins = sign * props.snap
  let a = n.a, b = n.b
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    let dd = sign
    if (mode.value === 'work-week') while (isWeekend(shift(a, dd, 0))) dd += sign // a work week has no weekend to land on
    a = shift(a, dd, 0); b = shift(b, dd, 0)
  }
  else if (n.row) return
  else if (e.shiftKey) { b = shift(b, 0, mins); if (b - a < props.snap * 60000) return }
  else { a = shift(a, 0, mins); b = shift(b, 0, mins) }
  if (!change(n, a, b)) return
  if (idx(a) < 0 || idx(a) > days.value.length - 1) date.value = toISO(a) // follow it into the next or the previous period
  say(n.row ? `${n.ev.title} moved to ${fmtLong(a)}` : `${n.ev.title}: ${fmtLong(a)}, ${period(minsOf(a), minsOf(b))}`)
}
// The grid is one tab stop with a cursor of its own: a time slot the arrow keys move and Enter fills.
const cursor = ref(null) // { day, min }
const cursorOn = ref(false)
function showCursor() {
  const { S, E } = range.value, N = days.value.length, t = idx(today.value), c = cursor.value || { day: t >= 0 && t < N ? t : 0, min: 9 * 60 }
  cursor.value = { day: clamp(c.day, 0, N - 1), min: clamp(c.min, S, E - props.snap) }
  cursorOn.value = true
  tell()
}
function tell() {
  const c = cursor.value
  say(`${fmtLong(days.value[c.day])}, ${hm(c.min)}`)
  nextTick(() => root.value?.querySelector('[data-cursor]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }))
}
function onGridFocus(e) { if (e.target === e.currentTarget && !props.readonly && e.target.matches(':focus-visible')) showCursor() }
function onGridKey(e) {
  if (e.target !== e.currentTarget || props.readonly) return
  const { S, E } = range.value, N = days.value.length, last = E - props.snap
  const arrow = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key]
  if (arrow || e.key === 'Home' || e.key === 'End') {
    e.preventDefault()
    if (!cursorOn.value) return showCursor()
    let { day, min } = cursor.value
    if (e.key === 'Home') min = S
    else if (e.key === 'End') min = last
    else { day += arrow[0]; min = clamp(min + arrow[1] * props.snap, S, last) }
    if (day < 0) { go(-1); day = N - 1 } else if (day > N - 1) { go(1); day = 0 }
    cursor.value = { day, min }
    nextTick(tell) // after the parent has moved the period, when the keys ran off the end of it
  }
  else if ((e.key === 'Enter' || e.key === ' ') && cursorOn.value) { e.preventDefault(); if (!e.repeat) createAt(cursor.value.day, cursor.value.min) }
}
onBeforeUnmount(() => { clearInterval(clockTimer); headRO?.disconnect(); end() })
defineExpose({ scrollToTime })

const EV = {
  teal: 'bg-brand-50 text-brand-700 border-brand-500',
  blue: 'bg-blue-50 text-blue-700 border-blue-500 dark:bg-blue-500/15 dark:text-blue-300',
  violet: 'bg-violet-50 text-violet-700 border-violet-500 dark:bg-violet-500/15 dark:text-violet-300',
  amber: 'bg-amber-50 text-amber-700 border-amber-500 dark:bg-amber-500/15 dark:text-amber-300',
  red: 'bg-red-50 text-red-700 border-red-500 dark:bg-red-500/15 dark:text-red-300',
  green: 'bg-emerald-50 text-emerald-700 border-emerald-500 dark:bg-emerald-500/15 dark:text-emerald-300',
  orange: 'bg-orange-50 text-orange-700 border-orange-500 dark:bg-orange-500/15 dark:text-orange-300',
  gray: 'bg-surface-3 text-ink-2 border-ink-4',
}
const toneOf = (n) => EV[n.ev.tone] || EV.teal
const FOCUS = 'outline-none focus-visible:ring-2 focus-visible:ring-brand-500'
const GHOST = 'pointer-events-none rounded-md border-[1.5px] border-dashed border-brand-500 bg-brand-500/15 text-brand-700'
</script>
<template>
  <!-- relative: the visually hidden hints and the live region are absolutely positioned and must stay inside this box. -->
  <div ref="root" role="group" :aria-label="`${label}, ${title}`" class="relative min-w-0 overflow-hidden rounded-xl border border-line bg-surface">
    <div v-if="toolbar" class="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-line px-3 py-2.5 sm:px-4">
      <BtnGroup>
        <Btn icon="chevron-left" :title="`Previous ${unit}`" @click="go(-1)" />
        <Btn @click="goToday">Today</Btn>
        <Btn icon="chevron-right" :title="`Next ${unit}`" @click="go(1)" />
      </BtnGroup>
      <h3 data-title class="min-w-0 text-[15px] font-semibold tracking-[-0.01em] text-ink sm:text-[17px]" aria-live="polite">{{ title }}</h3>
      <span class="flex-1" />
      <slot name="toolbar" />
      <Segmented v-if="viewItems.length > 1" :items="viewItems" :model-value="mode" size="sm" @update:model-value="(v) => (view = v)" />
    </div>

    <div ref="scroller" data-scroller class="relative overflow-auto overscroll-contain scrollbar-thin" :style="{ maxHeight: typeof height === 'number' ? height + 'px' : height, scrollPaddingTop: headH + 'px', scrollPaddingLeft: timeW + 'px' }">
      <div class="relative" :style="{ minWidth: strip ? timeW + days.length * 96 + 'px' : undefined }">
        <!-- Day names and the all-day row stay put while the hours scroll under them. -->
        <div ref="head" class="sticky top-0 z-20 grid border-b border-line bg-surface" :style="{ gridTemplateColumns: cols }">
          <div class="sticky left-0 z-[3] border-r border-line bg-surface" />
          <div v-for="d in days" :key="+d" :data-day="toISO(d)" :class="['flex min-w-0 justify-center border-r border-line py-1.5 last:border-r-0', isWeekend(d) && 'bg-surface-2']">
            <component :is="canOpenDay ? 'button' : 'div'" :type="canOpenDay ? 'button' : undefined" :title="canOpenDay ? `Open ${fmtLong(d)} as a day` : undefined"
              :aria-label="fmtLong(d) + (isToday(d) ? ', today' : '')" :aria-current="isToday(d) ? 'date' : undefined" @click="canOpenDay && openDay(d)"
              :class="['flex items-center gap-1.5 rounded-lg px-1.5 py-0.5', canOpenDay && 'hover:bg-surface-3 focus-visible:focus-ring']">
              <span :class="['text-[11.5px] font-semibold', isToday(d) ? 'text-brand-700' : 'text-ink-3']">{{ DOW[(d.getDay() + 6) % 7] }}</span>
              <span :class="['num grid size-6 place-items-center rounded-full text-[13px] font-semibold', isToday(d) ? 'bg-brand-500 text-on-brand' : 'text-ink']">{{ d.getDate() }}</span>
            </component>
          </div>
          <div class="sticky left-0 z-[3] border-r border-t border-line bg-surface pr-1.5 pt-2 text-right text-[10.5px] leading-3 text-ink-4">All day</div>
          <div data-allday class="relative grid min-h-[32px] select-none content-start gap-y-0.5 border-t border-line py-1" :style="{ gridColumn: '2 / -1', gridTemplateColumns: dayCols, gridAutoRows: '22px' }" @pointerdown="onRowDown" @contextmenu="onMenu">
            <div class="pointer-events-none absolute inset-0 grid" :style="{ gridTemplateColumns: dayCols }" aria-hidden="true">
              <i v-for="d in days" :key="+d" :class="['border-r border-line last:border-r-0', isToday(d) ? 'bg-brand-50/50' : isWeekend(d) && 'bg-surface-2']" />
            </div>
            <div v-for="b in bars" :key="b.n.id" :data-ev="b.n.id" role="button" tabindex="0" :title="b.n.ev.title" :style="{ gridColumn: `${b.from + 1} / ${b.to + 2}`, gridRow: b.lane + 1 }"
              :aria-label="`${b.n.ev.title}, all day, ${fmtRange(b.n.a, lastDay(b.n))}${b.n.ev.locked ? ', locked' : ''}`" :aria-describedby="movable(b.n) ? `${uid}-row` : undefined"
              :class="['relative z-[1] mx-0.5 flex min-w-0 items-center gap-1 rounded-[5px] border-l-[3px] px-1.5 text-[11.5px] font-semibold', FOCUS, toneOf(b.n), b.before && 'rounded-l-none', b.after && 'rounded-r-none',
                movable(b.n) ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer', drag?.id === b.n.id && 'opacity-40']"
              @pointerdown="onEvDown($event, { n: b.n, lane: b.lane })" @click="onEvClick($event, b.n)" @keydown="onEvKey($event, b.n)" @focus="onEvFocus">
              <!-- The name sticks beside the time column, so a long bar still says what it is when the strip has scrolled sideways. -->
              <span class="sticky flex min-w-0 items-center gap-1" :style="{ left: timeW + 8 + 'px' }"><Icon v-if="b.n.ev.locked" name="lock" class="!size-3 opacity-70" /><span class="truncate">{{ b.n.ev.title }}</span></span>
            </div>
            <div v-if="ghost?.bar" data-ghost :class="['relative z-[2] mx-0.5', GHOST]" :style="{ gridColumn: `${ghost.bar.from + 1} / ${ghost.bar.to + 2}`, gridRow: (drag.lane || 0) + 1 }" />
          </div>
        </div>

        <div class="grid" :style="{ gridTemplateColumns: cols, height: (range.T / 60) * hourHeight + 'px' }">
          <div class="sticky left-0 z-10 border-r border-line bg-surface" aria-hidden="true">
            <span v-for="(m, k) in hours" :key="m" class="num absolute right-1.5 whitespace-nowrap text-[10.5px] leading-3 text-ink-4" :style="{ top: `calc(${pct(m)}% ${k ? '- 6px' : '+ 3px'})` }">{{ hm(m) }}</span>
          </div>
          <div ref="daysEl" data-grid role="group" :tabindex="readonly ? undefined : 0" :aria-label="readonly ? undefined : 'Time grid'" :aria-describedby="readonly ? undefined : `${uid}-grid`"
            class="relative grid select-none outline-none" :style="{ gridColumn: '2 / -1', gridTemplateColumns: dayCols }"
            @pointerdown="onGridDown" @keydown="onGridKey" @focus="onGridFocus" @blur="cursorOn = false" @contextmenu="onMenu">
            <div v-for="(d, i) in days" :key="+d" role="group" :aria-label="`${fmtLong(d)}, ${columns[i].length} ${columns[i].length === 1 ? 'event' : 'events'}`"
              :class="['relative min-w-0 border-r border-line last:border-r-0', isToday(d) ? 'bg-brand-50/40' : isWeekend(d) && 'bg-surface-2', !readonly && 'cursor-cell']">
              <!-- The gutter on the right is always free, so there is somewhere to click for a new event beside a full slot. -->
              <div class="absolute inset-y-0 left-0.5 right-2">
                <div v-for="g in columns[i]" :key="`${g.n.id}:${i}`" :data-ev="g.n.id" role="button" tabindex="0" :style="box(g)" :title="`${g.n.ev.title}, ${period(g.s, g.e)}${g.n.ev.sub ? ' · ' + g.n.ev.sub : ''}`"
                  :aria-label="`${g.n.ev.title}, ${period(g.s, g.e)}${g.n.ev.sub ? ', ' + g.n.ev.sub : ''}${g.n.ev.locked ? ', locked' : ''}`" :aria-describedby="movable(g.n) ? `${uid}-ev` : undefined"
                  :class="['absolute z-[1] overflow-hidden rounded-md bg-surface hover:z-[5] focus-visible:z-[5]', FOCUS, movable(g.n) ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer', drag?.id === g.n.id && 'opacity-40']"
                  @pointerdown="onEvDown($event, g)" @click="onEvClick($event, g.n)" @keydown="onEvKey($event, g.n)" @focus="onEvFocus">
                  <div :class="['h-full border-l-[3px] px-1.5 text-[11.5px] leading-[15px]', g.px < 34 ? 'py-px' : 'py-1', toneOf(g.n)]">
                    <slot name="event" :event="g.n.ev" :time="period(g.s, g.e)" :compact="g.px < 34">
                      <div class="flex min-w-0 items-center gap-1">
                        <Icon v-if="g.n.ev.locked" name="lock" class="!size-3 opacity-70" />
                        <span class="truncate"><b class="font-semibold">{{ g.n.ev.title }}</b><span v-if="g.px < 34" class="num ml-1.5 font-medium opacity-80">{{ hm(g.s) }}</span></span>
                      </div>
                      <div v-if="g.px >= 34" class="num truncate text-[11px] font-medium opacity-80">{{ period(g.s, g.e) }}</div>
                      <div v-if="g.px >= 52 && g.n.ev.sub" class="truncate text-[11px] opacity-80">{{ g.n.ev.sub }}</div>
                    </slot>
                  </div>
                  <span v-if="movable(g.n) && g.tail" data-resize class="absolute inset-x-0 bottom-0 h-1.5 cursor-ns-resize" />
                </div>
              </div>
              <template v-if="ghost?.segs">
                <div v-for="g in ghost.segs.filter((x) => x.day === i)" :key="g.s" data-ghost :class="['absolute inset-x-0.5 z-[6] overflow-hidden px-1.5 py-px text-[11px] font-semibold leading-[15px]', GHOST]"
                  :style="{ top: pct(g.s) + '%', height: ((g.e - g.s) / range.T) * 100 + '%' }"><span class="num">{{ period(g.s, g.e) }}</span></div>
              </template>
              <div v-if="cursorOn && cursor.day === i" data-cursor class="pointer-events-none absolute inset-x-0.5 z-[6] rounded-md border-2 border-brand-500 bg-brand-500/10 px-1.5 text-[11px] font-semibold leading-[18px] text-brand-700"
                :style="{ top: pct(cursor.min) + '%', height: (Math.min(duration, range.E - cursor.min) / range.T) * 100 + '%', scrollMargin: '8px' }"><span class="num">{{ hm(cursor.min) }}</span></div>
              <div v-if="isToday(d) && showNow" data-now class="pointer-events-none absolute inset-x-0 z-[4] border-t-2 border-red-500" :style="{ top: pct(nowMin) + '%' }"><i class="absolute -top-[5px] left-0 size-2 rounded-full bg-red-500" /></div>
            </div>
            <!-- Hour lines are drawn over the column backgrounds and under the events. -->
            <div class="pointer-events-none absolute inset-0" aria-hidden="true">
              <i v-for="l in lines" :key="l.m" :class="['absolute inset-x-0 border-t', l.half ? 'border-dashed border-line/60' : 'border-line']" :style="{ top: pct(l.m) + '%' }" />
            </div>
          </div>
        </div>
      </div>
    </div>
    <span :id="`${uid}-grid`" class="sr-only">Use the arrow keys to choose a time, then press Enter to add an event there.</span>
    <span :id="`${uid}-ev`" class="sr-only">Press Enter to open. Hold Alt and press the arrow keys to move it. Hold Alt and Shift and press up or down to change its length.</span>
    <span :id="`${uid}-row`" class="sr-only">Press Enter to open. Hold Alt and press left or right to move it by a day.</span>
    <span class="sr-only" aria-live="polite" aria-atomic="true">{{ live }}</span>
  </div>
</template>
