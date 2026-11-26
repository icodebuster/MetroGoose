import { getCurrentInstance, onBeforeUnmount, onMounted, ref } from 'vue'
import { fmt, fmtShort } from '@/lib/dates'
import { demoNow, fullWhen, toDate } from './timeAgo'

/**
 * The clock and the wording behind <RelativeTime>.
 *   const now = useRelativeClock()      in a component: now() is the current time and re-runs whatever reads it on every tick
 *   describeTime('2026-10-06T09:12', now(), { format, threshold, due, soon, prefix })
 *     -> { valid, text: '8 min ago', state: 'past' | 'future' | 'overdue' | 'soon' | 'later', datetime, title, dated }
 *   relativeClock.speed(60)             demos and tests: a minute passes every second. relativeClock.reset() puts it back.
 * One timer serves every instance on the page. It starts with the first one mounted, stops with the last one removed, and
 * pauses while the tab is hidden (the labels are brought up to date the moment the tab is shown again).
 * "Now" follows the rule in timeAgo.js: the prototype's demo day (TODAY in lib/dates) at the real clock time.
 * The wording matches timeAgo(): 'just now', '12 min ago', '3 h ago', '4 days ago', '3 weeks ago', and adds the future ('in 3 days').
 */
const tick = ref(0)
let timer = null
let users = 0
let rate = 1
let anchorAt = null // virtual time (ms) at anchorReal while the clock is sped up; null follows demoNow()
let anchorReal = 0

// Nothing shown is finer than a minute, so a tick every 10 s keeps "8 min ago" honest. A faster clock ticks faster, down to 4 a second.
const period = () => Math.max(250, Math.min(10000, 10000 / rate))
function start() {
  if (timer || !users || typeof document === 'undefined' || document.hidden) return
  timer = setInterval(() => { tick.value++ }, period())
}
function stop() { clearInterval(timer); timer = null }
function onVisibility() {
  if (document.hidden) stop()
  else { tick.value++; start() }
}

const clockMs = () => (anchorAt == null ? demoNow().getTime() : anchorAt + (Date.now() - anchorReal) * rate)
/** The current time. Reactive: a computed or a template that calls it runs again on every tick. */
export function clockNow() {
  tick.value // eslint-disable-line no-unused-expressions
  return new Date(clockMs())
}
/** Call in setup(). Counts the component as a user of the shared timer and returns clockNow. */
export function useRelativeClock() {
  if (getCurrentInstance()) {
    onMounted(() => {
      if (++users === 1) document.addEventListener('visibilitychange', onVisibility)
      start()
    })
    onBeforeUnmount(() => {
      if (--users > 0) return
      users = 0
      stop()
      document.removeEventListener('visibilitychange', onVisibility)
    })
  }
  return clockNow
}
export const relativeClock = {
  /** Run the clock n times faster, from where it is now. 60: a minute a second. 3600: an hour a second. */
  speed(n = 1) {
    const at = clockMs()
    rate = n > 0 ? n : 1
    anchorAt = at
    anchorReal = Date.now()
    stop(); start()
    tick.value++
  },
  /** Back to the real time at normal speed. */
  reset() {
    rate = 1
    anchorAt = null
    stop(); start()
    tick.value++
  },
  get rate() { return rate },
}

/* ---- wording ---- */
const DAY = 86400000
const p2 = (n) => String(n).padStart(2, '0')
const dayStart = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate())
/** A string without a time ('2026-10-09') is a whole day: it is "today" all day and never "in 5 h". */
const isTimed = (at) => typeof at !== 'string' || /T\d{2}:\d{2}/.test(at)

/** How far `d` is from `now`: { dir: -1 past | 0 now | 1 future, n, unit, days }. Minutes inside the hour, hours inside the day, then whole days. */
function gap(d, now, timed) {
  const days = Math.round((dayStart(d) - dayStart(now)) / DAY)
  if (timed) {
    const ms = d - now, a = Math.abs(ms), dir = ms < 0 ? -1 : 1
    if (a < 60000) return { dir: 0, n: 0, unit: 'now', days, ahead: ms > 0 }
    if (a < 3600000) return { dir, n: Math.floor(a / 60000), unit: 'min', days }
    if (days === 0) return { dir, n: Math.floor(a / 3600000), unit: 'h', days }
  }
  const abs = Math.abs(days), dir = Math.sign(days)
  if (abs === 0) return { dir: 0, n: 0, unit: 'today', days }
  if (abs < 14) return { dir, n: abs, unit: 'day', days }
  if (abs < 60) return { dir, n: Math.round(abs / 7), unit: 'week', days }
  if (abs < 365) return { dir, n: Math.round(abs / 30), unit: 'month', days }
  return { dir, n: Math.round(abs / 365), unit: 'year', days }
}
const SHORT = { min: 'm', h: 'h', day: 'd', week: 'w', month: 'mo', year: 'y' }
/** '8 min', '3 h', '2 days', '1 week'; short: '8m', '3h', '2d', '1w'. */
function amount(g, short) {
  if (short) return g.n + SHORT[g.unit]
  return g.unit === 'min' || g.unit === 'h' ? `${g.n} ${g.unit}` : `${g.n} ${g.unit}${g.n === 1 ? '' : 's'}`
}
const dateText = (d, now) => (d.getFullYear() === now.getFullYear() ? fmtShort(d) : fmt(d))

/**
 * Everything <RelativeTime> shows for one moment.
 * format: 'long' ("8 min ago", "in 3 days") | 'short' ("8m ago", "in 3d"). threshold: beyond that many days the date is shown instead.
 * due: deadline wording and a state of 'overdue', 'soon' (within `soon` days, default 3) or 'later'. prefix: a word in front ("Updated"), not used with due.
 */
export function describeTime(at, now = clockNow(), { format = 'long', threshold, due = false, soon = 3, prefix = '' } = {}) {
  const d = toDate(at)
  if (!d) return { valid: false, text: '', state: '', datetime: '', title: '', dated: false }
  const timed = isTimed(at), short = format === 'short'
  const g = gap(d, now, timed)
  const dated = threshold != null && Math.abs(g.days) > threshold
  const datetime = `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}${timed ? `T${p2(d.getHours())}:${p2(d.getMinutes())}` : ''}`
  let text, state
  if (due) {
    state = g.dir < 0 ? 'overdue' : g.days <= soon ? 'soon' : 'later'
    if (dated) text = g.dir < 0 ? `Overdue since ${dateText(d, now)}` : `Due ${dateText(d, now)}`
    else if (g.unit === 'now') text = 'Due now'
    else if (g.unit === 'today') text = 'Due today'
    else if (g.dir < 0) text = short ? `${amount(g, true)} overdue` : `Overdue by ${amount(g, false)}`
    else text = !short && g.unit === 'day' && g.n === 1 ? 'Due tomorrow' : `Due in ${amount(g, short)}`
  } else {
    state = g.dir > 0 ? 'future' : 'past'
    if (dated) text = dateText(d, now)
    else if (g.unit === 'now') text = short || g.ahead ? 'now' : 'just now'
    else if (g.unit === 'today') text = 'today'
    else if (!short && g.unit === 'day' && g.n === 1) text = g.dir < 0 ? 'yesterday' : 'tomorrow'
    else text = g.dir < 0 ? `${amount(g, short)} ago` : `in ${amount(g, short)}`
    if (prefix) text = `${prefix} ${text}`
  }
  return { valid: true, text, state, datetime, title: fullWhen(at), dated }
}
