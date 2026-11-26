/**
 * Durations as people write them. <DurationInput> is built on these; import them to print or read a duration anywhere else.
 *   parseDuration('1d 4h')                          // 720  (minutes; a day is 8 hours unless hoursPerDay says otherwise)
 *   parseDuration('2:30')                           // 150  also '2h 30m', '2.5h', '150m', ':45', '2h 30' and '90'
 *   formatDuration(150)                             // '2h 30m'
 *   formatDuration(150, { display: 'long' })        // '2 hours 30 minutes'
 *   formatDuration(150, { display: 'decimal' })     // '2.5 h'
 *   formatDuration(720, { days: true })             // '1d 4h'  (without days: '12h')
 * parseDuration returns whole minutes, null for empty text and undefined for text it cannot read.
 * A bare whole number is minutes ('90'); pass { unit: 'h' } to read it as hours. A bare decimal ('1.5') is always hours.
 */
const UNIT = { d: 'd', day: 'd', days: 'd', h: 'h', hr: 'h', hrs: 'h', hour: 'h', hours: 'h', m: 'm', min: 'm', mins: 'm', minute: 'm', minutes: 'm' }
const PAIR = /^(\d+(?:\.\d+)?|\.\d+)\s*([a-z]+)\.?\s*(?:,|and\b)?\s*/

export function parseDuration(text, { hoursPerDay = 8, unit = 'm' } = {}) {
  const t = String(text ?? '').trim().toLowerCase()
  if (!t) return null
  const per = { d: hoursPerDay * 60, h: 60, m: 1 }
  // 2:30 and :45
  const clock = t.match(/^(\d*):(\d{1,2})$/)
  if (clock) return Number(clock[2]) < 60 ? Number(clock[1] || 0) * 60 + Number(clock[2]) : undefined
  // A bare number: whole = minutes (or the given unit), decimal = hours.
  if (/^(\d+(\.\d+)?|\.\d+)$/.test(t)) return Math.round(Number(t) * (t.includes('.') ? 60 : per[unit] || 1))
  // Number and unit pairs: 1d 4h, 2h30m, 2 hours and 30 minutes. Each unit once.
  let rest = t, total = 0, last = null
  const seen = new Set()
  while (rest) {
    const p = rest.match(PAIR)
    if (p) {
      const u = UNIT[p[2]]
      if (!u || seen.has(u)) return undefined
      seen.add(u)
      total += Number(p[1]) * per[u]
      last = u
      rest = rest.slice(p[0].length)
      continue
    }
    // "2h 30" and "1d 4": a trailing whole number is the next unit down.
    if (/^\d+$/.test(rest) && (last === 'd' || last === 'h') && !seen.has(last === 'd' ? 'h' : 'm')) { total += Number(rest) * (last === 'd' ? 60 : 1); break }
    return undefined
  }
  return Math.round(total)
}

export function formatDuration(minutes, { display = 'short', hoursPerDay = 8, days = false } = {}) {
  if (minutes == null || minutes === '' || !Number.isFinite(Number(minutes))) return ''
  const total = Math.round(Number(minutes))
  const sign = total < 0 ? '-' : ''
  let rest = Math.abs(total)
  if (display === 'decimal') return `${sign}${Math.round((rest / 60) * 100) / 100} h`
  const perDay = Math.round(hoursPerDay * 60)
  const d = days && perDay > 0 ? Math.floor(rest / perDay) : 0
  rest -= d * perDay
  const h = Math.floor(rest / 60), m = rest % 60
  const part = (n, short, word) => (display === 'long' ? `${n} ${word}${n === 1 ? '' : 's'}` : `${n}${short}`)
  const out = []
  if (d) out.push(part(d, 'd', 'day'))
  if (h) out.push(part(h, 'h', 'hour'))
  if (m || !out.length) out.push(part(m, 'm', 'minute'))
  return sign + out.join(' ')
}
