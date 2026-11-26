/** Small date helpers for the date pickers (no library needed). Dates are plain JS Dates at local midnight. */
export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
export const MONTHS_LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
export const DOW = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
export const DOW_SHORT = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']

/** Today at local midnight, fixed when the app loads. */
export const TODAY = (() => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()) })()

export const sameDay = (a, b) => !!a && !!b && a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()
export const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)
export const addMonths = (d, n) => new Date(d.getFullYear(), d.getMonth() + n, 1)
export const startOfWeek = (d) => addDays(d, -((d.getDay() + 6) % 7))
export const fmt = (d) => (d ? `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}` : '')
export const fmtLong = (d) => (d ? `${DOW[(d.getDay() + 6) % 7]} ${fmt(d)}` : '')
export const fmtShort = (d) => (d ? `${d.getDate()} ${MONTHS[d.getMonth()]}` : '')

/** Parse "27/04/2026", "27/4/26", "27 Apr 2026", "Mon 27 Apr 2026", "2026-04-27", "today", "tomorrow", "+3". */
export function parseDate(s) {
  if (s instanceof Date) return s
  if (!s) return null
  const t = String(s).trim().toLowerCase()
  if (t === 'today') return TODAY
  if (t === 'tomorrow') return addDays(TODAY, 1)
  if (t === 'yesterday') return addDays(TODAY, -1)
  let m = t.match(/^\+(\d+)$/)
  if (m) return addDays(TODAY, +m[1])
  m = t.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/)
  if (m) return valid(+m[1], +m[2] - 1, +m[3])
  m = t.match(/^(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?/)
  if (m) return valid(m[3] ? year(+m[3]) : TODAY.getFullYear(), +m[2] - 1, +m[1])
  m = t.replace(/^(mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+/, '').match(/^(\d{1,2})\s+([a-z]{3})[a-z]*\.?(?:\s+(\d{2,4}))?/)
  if (m) { const mi = MONTHS.findIndex((x) => x.toLowerCase() === m[2]); if (mi >= 0) return valid(m[3] ? year(+m[3]) : TODAY.getFullYear(), mi, +m[1]) }
  return null
}
const year = (y) => (y < 100 ? 2000 + y : y)
function valid(y, mo, d) { const x = new Date(y, mo, d); return x.getMonth() === mo && x.getDate() === d ? x : null }

/** 6-week grid of dates for the month containing `month`. */
export function monthGrid(month) {
  const first = new Date(month.getFullYear(), month.getMonth(), 1)
  const start = startOfWeek(first)
  return Array.from({ length: 42 }, (_, i) => addDays(start, i))
}

/** Times in 15-minute steps, e.g. "7:30 am". */
export const TIMES = Array.from({ length: 24 * 4 }, (_, i) => {
  const h = Math.floor(i / 4), mm = (i % 4) * 15
  return `${h % 12 || 12}:${String(mm).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`
})

/* ---- store helpers: ISO strings in, display strings out ---- */
export const toISO = (d) => (d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}` : '')
/** Parse an ISO date or datetime ('2026-04-30' / '2026-04-30T17:00' / full timestamp) or any text parseDate understands. */
export function parseAny(s) {
  if (!s) return null
  if (s instanceof Date) return s
  const m = String(s).match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/)
  if (m) return new Date(+m[1], +m[2] - 1, +m[3], m[4] ? +m[4] : 0, m[5] ? +m[5] : 0)
  return parseDate(s)
}
export const timeOf = (s) => { const m = String(s || '').match(/T(\d{2}):(\d{2})/); if (!m) return ''; const h = +m[1]; return `${h % 12 || 12}:${m[2]} ${h < 12 ? 'am' : 'pm'}` }
/** '2026-04-30' -> '30 Apr 2026'; '2026-04-30T17:00' -> '30 Apr 2026, 5:00 pm'; timestamps -> date + time. */
export function fmtAny(s, opts = {}) {
  const d = parseAny(s)
  if (!d) return ''
  const hasTime = /T\d{2}:\d{2}/.test(String(s)) && !/T00:00:00/.test(String(s))
  const base = opts.long ? fmtLong(d) : opts.short ? fmtShort(d) : fmt(d)
  return hasTime && !opts.dateOnly ? `${base}, ${timeOf(s) || `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')} ${d.getHours() < 12 ? 'am' : 'pm'}`}` : base
}
export const daysBetween = (a, b = TODAY) => Math.round((parseAny(b) - parseAny(a)) / 86400000)
/** Relative wording: 'today', 'in 3 days', '2 weeks ago', '3 months ago'. */
export function relative(s) {
  const d = parseAny(s)
  if (!d) return ''
  const diff = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - TODAY) / 86400000)
  const abs = Math.abs(diff)
  const unit = abs < 1 ? 'today' : abs === 1 ? '1 day' : abs < 14 ? `${abs} days` : abs < 60 ? `${Math.round(abs / 7)} weeks` : abs < 365 ? `${Math.round(abs / 30)} months` : `${Math.round(abs / 365)} years`
  if (unit === 'today') return diff === 0 ? 'today' : diff < 0 ? 'yesterday' : 'tomorrow'
  return diff < 0 ? `${unit} ago` : `in ${unit}`
}
/** Timestamp -> 'Today, 9:12 am' / 'Yesterday' / '2 Oct 2026'. */
export function fmtWhen(s) {
  const d = parseAny(s)
  if (!d) return ''
  const diff = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - TODAY) / 86400000)
  const t = `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')} ${d.getHours() < 12 ? 'am' : 'pm'}`
  if (diff === 0) return `Today, ${t}`
  if (diff === -1) return `Yesterday, ${t}`
  return fmt(d)
}

/* ---- added with the component library: months, ranges, day rules and financial years ---- */
export const startOfMonth = (d) => new Date(d.getFullYear(), d.getMonth(), 1)
export const endOfMonth = (d) => new Date(d.getFullYear(), d.getMonth() + 1, 0)
export const isWeekend = (d) => d.getDay() === 0 || d.getDay() === 6
/** Days from a to b counting both ends (9-13 Nov = 5). Safe across daylight saving changes. */
export const daysInclusive = (a, b) => Math.round((new Date(b.getFullYear(), b.getMonth(), b.getDate()) - new Date(a.getFullYear(), a.getMonth(), a.getDate())) / 86400000) + 1
/** '9 Nov 2026', '9-13 Nov 2026', '28 Oct - 13 Nov 2026', '28 Dec 2026 - 3 Jan 2027'. */
export function fmtRange(a, b) {
  if (!a) return ''
  if (!b || sameDay(a, b)) return fmt(a)
  if (a.getFullYear() !== b.getFullYear()) return `${fmt(a)} - ${fmt(b)}`
  if (a.getMonth() !== b.getMonth()) return `${fmtShort(a)} - ${fmt(b)}`
  return `${a.getDate()}-${fmt(b)}`
}
/** Short hint for a preset: '6 Oct', '5-11 Oct', '30 Sep-6 Oct', whole months 'Oct-Dec' (one whole month: 'Oct'). */
export function fmtRangeShort(a, b) {
  if (!a) return ''
  if (!b || sameDay(a, b)) return fmtShort(a)
  const whole = a.getDate() === 1 && addDays(b, 1).getDate() === 1
  if (whole) return a.getMonth() === b.getMonth() && a.getFullYear() === b.getFullYear() ? MONTHS[a.getMonth()] : `${MONTHS[a.getMonth()]}-${MONTHS[b.getMonth()]}`
  if (a.getMonth() === b.getMonth() && a.getFullYear() === b.getFullYear()) return `${a.getDate()}-${fmtShort(b)}`
  return `${fmtShort(a)}-${fmtShort(b)}`
}
/** Month keys for month pickers: Date -> '2026-10'; '2026-10' / '2026-10-06' / 'today' / Date -> the 1st of that month. */
export const toMonthKey = (d) => (d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` : '')
export function parseMonthKey(s) {
  if (!s) return null
  const m = String(s).match(/^(\d{4})-(\d{1,2})$/)
  const d = m ? new Date(+m[1], +m[2] - 1, 1) : parseAny(s)
  return d ? new Date(d.getFullYear(), d.getMonth(), 1) : null
}
/** 'October 2026' */
export const fmtMonth = (d) => (d ? `${MONTHS_LONG[d.getMonth()]} ${d.getFullYear()}` : '')

/**
 * Which days a date picker may pick. Returns (date) => '' when the day is allowed, otherwise the reason (used as the day's tooltip
 * and in the footer when a typed date is rejected): 'No future dates', 'Earliest is 9 Nov 2026', 'Christmas Day', 'No weekends'.
 * min / max: Date, ISO or anything parseDate reads ('today', '+30'). disabled: ISO array, { '2026-12-25': 'Christmas Day' },
 * or (date) => boolean | reason. Named days win over the weekend rule, so a Saturday holiday still shows its name.
 */
export function dayRules({ min, max, disabled, noWeekends } = {}) {
  const day = (s) => { const d = s instanceof Date ? s : parseDate(s); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }
  const lo = day(min), hi = day(max)
  const list = Array.isArray(disabled) ? new Set(disabled.map((s) => toISO(day(s)))) : null
  const named = disabled && typeof disabled === 'object' && !Array.isArray(disabled) ? disabled : null
  return (d) => {
    if (!d) return ''
    if (lo && d < lo) return sameDay(lo, TODAY) ? 'No past dates' : `Earliest is ${fmt(lo)}`
    if (hi && d > hi) return sameDay(hi, TODAY) ? 'No future dates' : `Latest is ${fmt(hi)}`
    const iso = toISO(d)
    if (list?.has(iso)) return 'Not available'
    if (named?.[iso]) return typeof named[iso] === 'string' ? named[iso] : 'Not available'
    if (typeof disabled === 'function') { const r = disabled(d); if (r) return typeof r === 'string' ? r : 'Not available' }
    if (noWeekends && isWeekend(d)) return 'No weekends'
    return ''
  }
}
/** Allowed days from a to b (both ends), for "12 days, 8 working days". rule is a dayRules() function. */
export function countDays(a, b, rule) {
  let n = 0
  for (let d = a; d <= b; d = addDays(d, 1)) if (!rule || !rule(d)) n++
  return n
}

/**
 * Financial years, named by the calendar year they end in. Australia (startMonth 7, the default): FY2027 = 1 Jul 2026 - 30 Jun 2027,
 * Q1 = Jul-Sep, Q2 = Oct-Dec, Q3 = Jan-Mar, Q4 = Apr-Jun. startMonth is 1-12: 4 for a UK-style April year, 1 when the FY is the calendar year.
 */
export const fyOf = (d, startMonth = 7) => (startMonth === 1 || d.getMonth() < startMonth - 1 ? d.getFullYear() : d.getFullYear() + 1)
/** [first day, last day] of a FY. */
export function fyRange(fy, startMonth = 7) {
  const from = new Date(startMonth === 1 ? fy : fy - 1, startMonth - 1, 1)
  return [from, new Date(from.getFullYear() + 1, from.getMonth(), 0)]
}
/** The FY quarter a date falls in: { fy, q }. */
export function fyQuarter(d, startMonth = 7) {
  return { fy: fyOf(d, startMonth), q: Math.floor(((d.getMonth() - (startMonth - 1) + 12) % 12) / 3) + 1 }
}
/** [first day, last day] of quarter q (1-4) of a FY. */
export function fyQuarterRange(fy, q, startMonth = 7) {
  const [from] = fyRange(fy, startMonth)
  const a = new Date(from.getFullYear(), from.getMonth() + (q - 1) * 3, 1)
  return [a, new Date(a.getFullYear(), a.getMonth() + 3, 0)]
}
/** The 12 months of a FY, as the 1st of each month, in FY order. */
export function fyMonths(fy, startMonth = 7) {
  const [from] = fyRange(fy, startMonth)
  return Array.from({ length: 12 }, (_, i) => new Date(from.getFullYear(), from.getMonth() + i, 1))
}
