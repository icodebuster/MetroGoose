import { ref } from 'vue'
import { TODAY, fmtLong, parseAny, relative, sameDay } from '@/lib/dates'

/**
 * Relative time for activity rows, shared by <CommentThread> and <NotificationList>.
 *   timeAgo('2026-10-06T09:12')   'just now' | '12 min ago' | '3 h ago' | 'yesterday' | '4 days ago' | '3 weeks ago'
 *   fullWhen('2026-10-06T09:12')  'Tue 6 Oct 2026, 9:12 am' (for a title attribute)
 *   dayBucket('2026-10-05T16:05') 'Today' | 'Yesterday' | 'Earlier this week' | 'Older'
 *   stampNow()                    '2026-10-06T14:03:27', the `at` for a record created this moment
 * `at` is a Date, a time in ms, or a string lib/dates can read. Strings are read as lib/dates reads them everywhere else:
 * the digits are wall-clock time and a trailing Z is ignored.
 * "Now" is the prototype's demo day (TODAY in lib/dates) at the real clock time, the same rule as now() in the store.
 */
export function demoNow() {
  const t = new Date()
  return new Date(TODAY.getFullYear(), TODAY.getMonth(), TODAY.getDate(), t.getHours(), t.getMinutes(), t.getSeconds())
}
const p2 = (n) => String(n).padStart(2, '0')
export function stampNow() {
  const d = demoNow()
  return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}T${p2(d.getHours())}:${p2(d.getMinutes())}:${p2(d.getSeconds())}`
}
export function toDate(at) {
  const d = at instanceof Date ? at : typeof at === 'number' ? new Date(at) : parseAny(at)
  return d && !Number.isNaN(d.getTime()) ? d : null
}
const clock = (d) => `${d.getHours() % 12 || 12}:${p2(d.getMinutes())} ${d.getHours() < 12 ? 'am' : 'pm'}`
const hasTime = (at) => typeof at !== 'string' || /T\d{2}:\d{2}/.test(at)
const daysAgo = (d) => Math.round((TODAY - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 86400000)

// Labels that say "5 min ago" go stale on a page left open, so anything rendered with timeAgo() re-renders every half minute.
const tick = ref(0)
let timer = null
function live() {
  if (!timer && typeof window !== 'undefined') timer = setInterval(() => { tick.value++ }, 30000)
  return tick.value
}

export function timeAgo(at) {
  live()
  const d = toDate(at)
  if (!d) return ''
  if (!sameDay(d, TODAY) || !hasTime(at)) return daysAgo(d) === 1 ? 'yesterday' : relative(d) // the same wording as RelativeTime
  const mins = Math.floor((demoNow() - d) / 60000)
  if (mins < 0) return clock(d) // later today than the clock says: show the time instead of "in 2 hours"
  if (mins < 1) return 'just now'
  return mins < 60 ? `${mins} min ago` : `${Math.floor(mins / 60)} h ago`
}
export function fullWhen(at) {
  const d = toDate(at)
  return d ? (hasTime(at) ? `${fmtLong(d)}, ${clock(d)}` : fmtLong(d)) : ''
}
export function dayBucket(at) {
  const d = toDate(at)
  if (!d) return 'Older'
  const n = daysAgo(d)
  return n <= 0 ? 'Today' : n === 1 ? 'Yesterday' : n < 7 ? 'Earlier this week' : 'Older'
}
/** Sort key: newest first when used as (a, b) => stamp(b.at) - stamp(a.at). Unreadable dates sink to the end. */
export const stamp = (at) => toDate(at)?.getTime() ?? 0
