/**
 * Recurrence rules: the pure logic behind RecurrencePicker, usable on its own (a list cell, an email, a test).
 *   rule = { freq: 'none' | 'daily' | 'weekly' | 'monthly' | 'yearly', interval: 2,
 *            byDay: ['tue'],                                   weekly: which weekdays (mon tue wed thu fri sat sun)
 *            monthly: { mode: 'day', day: 15 }                 monthly, on a day of the month
 *                  or { mode: 'weekday', nth: 2, weekday: 'tue' }   monthly, on the second Tuesday (nth 1-4, or -1 for the last)
 *            end: { type: 'never' } or { type: 'on', date: '2027-06-30' } or { type: 'after', count: 10 } }
 *   start: the first date, an ISO string or a Date. It anchors the rule: the week a fortnight counts from, the day and month of a yearly rule.
 *
 *   normalizeRule(rule, start)                   the rule with every gap filled from the start date and every number in range
 *   describeRule(rule, start)                    'Every second Tuesday until 30 June 2027'
 *   ruleNote(rule, start)                        an extra sentence when short months change the day, else ''
 *   ruleProblem(rule, start)                     why the rule cannot run ('Pick an end date'), else ''
 *   nextOccurrences(rule, start, n, { from })    the first n dates as Dates; from: only dates on or after it
 *   countOccurrences(rule, start)                how many dates in all, Infinity when it never ends
 * Month ends and leap years: a date that a month does not have falls on that month's last day (the 31st in April is the 30th,
 * 29 February is the 28th in other years). Later months go back to the day asked for.
 */
import { MONTHS_LONG, TODAY, addDays, parseAny, startOfWeek, toISO } from '@/lib/dates'

export const FREQS = ['none', 'daily', 'weekly', 'monthly', 'yearly']
export const WEEKDAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
export const WEEKDAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
export const NTHS = [1, 2, 3, 4, -1]
export const NTH_NAMES = { 1: 'first', 2: 'second', 3: 'third', 4: 'fourth', '-1': 'last' }

const day = (s) => { const d = parseAny(s); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }
const weekdayOf = (d) => (d.getDay() + 6) % 7 // Monday is 0
const lastDay = (y, m) => new Date(y, m + 1, 0).getDate()
const clamp = (v, lo, hi, fallback) => { const n = Math.round(Number(v)); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : fallback }
/** '30 June 2027' */
export const longDate = (d) => (d ? `${d.getDate()} ${MONTHS_LONG[d.getMonth()]} ${d.getFullYear()}` : '')
/** A date `n` months after `d` that never spills into the month after (31 Jan + 1 month = 28 or 29 Feb). */
export function addMonthsClamped(d, n) {
  const first = new Date(d.getFullYear(), d.getMonth() + n, 1)
  return new Date(first.getFullYear(), first.getMonth(), Math.min(d.getDate(), lastDay(first.getFullYear(), first.getMonth())))
}

export function normalizeRule(rule, start) {
  const s = day(start) || TODAY, r = rule || {}, m = r.monthly || {}, e = r.end || {}
  const week = Math.ceil(s.getDate() / 7)
  const byDay = WEEKDAYS.filter((k) => Array.isArray(r.byDay) && r.byDay.includes(k))
  const until = e.type === 'on' ? day(e.date) : null
  return {
    freq: FREQS.includes(r.freq) ? r.freq : 'none',
    interval: clamp(r.interval, 1, 99, 1),
    byDay: byDay.length ? byDay : [WEEKDAYS[weekdayOf(s)]],
    monthly: m.mode === 'weekday'
      ? { mode: 'weekday', nth: NTHS.includes(m.nth) ? m.nth : week > 4 ? -1 : week, weekday: WEEKDAYS.includes(m.weekday) ? m.weekday : WEEKDAYS[weekdayOf(s)] }
      : { mode: 'day', day: clamp(m.day, 1, 31, s.getDate()) },
    end: e.type === 'on' ? { type: 'on', date: until ? toISO(until) : '' } : e.type === 'after' ? { type: 'after', count: clamp(e.count, 1, 999, 1) } : { type: 'never' },
  }
}

/** The date a monthly rule lands on in one month. */
function monthDate(y, m, monthly) {
  if (monthly.mode !== 'weekday') return new Date(y, m, Math.min(monthly.day, lastDay(y, m)))
  const want = WEEKDAYS.indexOf(monthly.weekday)
  if (monthly.nth === -1) { const last = lastDay(y, m); return new Date(y, m, last - ((weekdayOf(new Date(y, m, last)) - want + 7) % 7)) }
  return new Date(y, m, 1 + ((want - weekdayOf(new Date(y, m, 1)) + 7) % 7) + (monthly.nth - 1) * 7)
}
/** Every date of a normalized rule on or after `s`, in order, without its end. */
function* walk(r, s) {
  const k = r.interval
  if (r.freq === 'daily') for (let i = 0; ; i++) yield addDays(s, i * k)
  else if (r.freq === 'weekly') {
    const week = startOfWeek(s), days = r.byDay.map((x) => WEEKDAYS.indexOf(x))
    for (let i = 0; ; i++) for (const d of days) { const x = addDays(week, i * k * 7 + d); if (x >= s) yield x }
  } else if (r.freq === 'monthly') {
    for (let i = 0; ; i++) {
      const first = new Date(s.getFullYear(), s.getMonth() + i * k, 1)
      const x = monthDate(first.getFullYear(), first.getMonth(), r.monthly)
      if (x >= s) yield x
    }
  } else if (r.freq === 'yearly') {
    for (let i = 0; ; i++) { const y = s.getFullYear() + i * k; yield new Date(y, s.getMonth(), Math.min(s.getDate(), lastDay(y, s.getMonth()))) }
  }
}

export function nextOccurrences(rule, start, n = 5, { from } = {}) {
  const s = day(start) || TODAY, r = normalizeRule(rule, s), lo = day(from)
  if (r.freq === 'none') return n > 0 && (!lo || s >= lo) ? [s] : []
  const until = r.end.type === 'on' ? day(r.end.date) : null
  const max = r.end.type === 'after' ? r.end.count : Infinity
  const out = []
  let used = 0, guard = 0
  for (const d of walk(r, s)) {
    if (out.length >= n || used >= max || (until && d > until) || ++guard > 20000) break
    used++
    if (!lo || d >= lo) out.push(d)
  }
  return out
}

export function countOccurrences(rule, start) {
  const r = normalizeRule(rule, start)
  if (r.freq === 'none') return 1
  if (r.end.type === 'never' || (r.end.type === 'on' && !r.end.date)) return Infinity
  return nextOccurrences(r, start, 20000).length
}

const every = (k, unit) => (k === 1 ? `Every ${unit}` : k === 2 ? `Every second ${unit}` : `Every ${k} ${unit}s`)
const ordinal = (n) => { const v = n % 100, s = ['th', 'st', 'nd', 'rd']; return n + (s[(v - 20) % 10] || s[v] || s[0]) }
const list = (a) => (a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}`)

export function describeRule(rule, start) {
  const s = day(start) || TODAY, r = normalizeRule(rule, s), k = r.interval
  if (r.freq === 'none') return 'Does not repeat'
  let text
  if (r.freq === 'daily') text = every(k, 'day')
  else if (r.freq === 'weekly') {
    const names = r.byDay.map((x) => WEEKDAY_NAMES[WEEKDAYS.indexOf(x)])
    if (names.length === 7) text = k === 1 ? 'Every day' : `${every(k, 'week')}, every day`
    else if (r.byDay.join() === 'mon,tue,wed,thu,fri') text = k === 1 ? 'Every weekday' : `${every(k, 'week')} on weekdays`
    else if (names.length === 1 && k <= 2) text = every(k, names[0])
    else text = k === 1 ? `Every ${list(names)}` : `${every(k, 'week')} on ${list(names)}`
  } else if (r.freq === 'monthly') {
    const m = r.monthly
    text = m.mode === 'weekday'
      ? `The ${NTH_NAMES[m.nth]} ${WEEKDAY_NAMES[WEEKDAYS.indexOf(m.weekday)]} of ${every(k, 'month').toLowerCase()}`
      : `${every(k, 'month')} on the ${m.day >= 31 ? 'last day' : ordinal(m.day)}`
  } else text = `${every(k, 'year')} on ${s.getDate()} ${MONTHS_LONG[s.getMonth()]}`
  if (r.end.type === 'on' && r.end.date) text += ` until ${longDate(day(r.end.date))}`
  else if (r.end.type === 'after') text += r.end.count === 1 ? ', once' : `, ${r.end.count} times`
  return text
}

export function ruleNote(rule, start) {
  const s = day(start) || TODAY, r = normalizeRule(rule, s)
  if (r.freq === 'monthly' && r.monthly.mode === 'day' && (r.monthly.day === 29 || r.monthly.day === 30)) return `February has no ${ordinal(r.monthly.day)}${r.monthly.day === 29 ? ' in most years' : ''}, so it uses its last day.`
  if (r.freq === 'yearly' && s.getMonth() === 1 && s.getDate() === 29) return 'In years without a 29 February it falls on 28 February.'
  return ''
}

export function ruleProblem(rule, start) {
  const s = day(start) || TODAY, r = normalizeRule(rule, s)
  if (r.freq === 'none' || r.end.type !== 'on') return ''
  const until = day(r.end.date)
  if (!until) return 'Pick an end date'
  if (until < s) return 'The end date is before the start date'
  return nextOccurrences(r, s, 1).length ? '' : 'No date falls on or before the end date'
}
