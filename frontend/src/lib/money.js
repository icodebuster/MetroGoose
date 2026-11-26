/** Formatting for the money pages. Plain strings; templates decide styling. */
import { MONTHS, MONTHS_LONG } from '@/lib/dates'

const AUD = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', minimumFractionDigits: 2, maximumFractionDigits: 2 })
const AUD0 = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 })

/** $1,234.56. A missing value prints a dash. */
export const dollars = (n) => (n == null || Number.isNaN(Number(n)) ? '-' : AUD.format(Number(n)))
/** $1,235 for headline numbers and charts. */
export const dollars0 = (n) => (n == null || Number.isNaN(Number(n)) ? '-' : AUD0.format(Math.round(Number(n))))
/** +$1,234.56 / -$1,234.56, for amounts where the direction matters. */
export const signed = (n) => (n == null ? '-' : (n > 0 ? '+' : '') + AUD.format(Number(n)))
export const pct1 = (n) => (n == null ? '-' : `${Number(n).toFixed(1)}%`)

// A plain date ('2026-11-26') is used as written. A timestamp ('2026-11-26T14:40:00Z') is a moment, so it is shown in this device's time zone.
const parts = (iso) => {
  const s = String(iso || '')
  if (/T\d{2}:/.test(s)) { const d = new Date(s); if (!Number.isNaN(d.getTime())) return [d.getFullYear(), d.getMonth() + 1, d.getDate()] }
  const m = s.match(/^(\d{4})-(\d{2})(?:-(\d{2}))?/)
  return m ? [Number(m[1]), Number(m[2]), Number(m[3] || 1)] : null
}
/** '2026-11-26' -> '26 Nov 2026' */
export const day = (iso) => { const p = parts(iso); return p ? `${p[2]} ${MONTHS[p[1] - 1]} ${p[0]}` : '-' }
/** '2026-11-26' -> '26 Nov' */
export const dayShort = (iso) => { const p = parts(iso); return p ? `${p[2]} ${MONTHS[p[1] - 1]}` : '-' }
/** '2026-11' -> 'Nov 2026' (or 'Nov' with short) */
export const monthLabel = (key, short = false) => { const p = parts(key); return p ? (short ? MONTHS[p[1] - 1] : `${MONTHS[p[1] - 1]} ${p[0]}`) : key }
export const monthLong = (key) => { const p = parts(key); return p ? `${MONTHS_LONG[p[1] - 1]} ${p[0]}` : key }

export const NATURE_LABEL = { fixed: 'Fixed', variable: 'Variable', one_time: 'One-time', recurring: 'Recurring', savings: 'Savings', transfer: 'Transfer' }
export const FLOW_LABEL = { income: 'Income', expense: 'Expense', savings_in: 'Savings in', savings_out: 'Savings out', transfer: 'Internal transfer' }
export const FLOW_TONE = { income: 'green', expense: 'gray', savings_in: 'violet', savings_out: 'violet', transfer: 'blue' }
/** Per week -> per fortnight, month, year. */
export const perPeriod = (weekly, period) => weekly * ({ week: 1, fortnight: 2, month: 52 / 12, year: 52 }[period] || 1)
