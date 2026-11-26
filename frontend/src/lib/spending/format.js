/** Formatting for the Coles spending pages: dollars with cents, and dates kept as calendar days (YYYY-MM-DD, formatted in UTC). */
const currency = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD' })
const currencyWhole = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 })

export const money = (v) => currency.format(v ?? 0)
export const moneyWhole = (v) => currencyWhole.format(v ?? 0)

export function moneyCompact(v) {
  if (Math.abs(v) >= 1000) return `$${(v / 1000).toFixed(v % 1000 === 0 ? 0 : 1)}K`
  return `$${Math.round(v)}`
}

/** Bank match of an invoice: the badge text, tone and icon for each match_status. */
export const MATCH = {
  linked: { label: 'Linked to bank', tone: 'green', icon: 'link' },
  awaiting_statement: { label: 'Awaiting statement', tone: 'amber', icon: 'clock' },
  no_bank_match: { label: 'Not found in bank', tone: 'gray', icon: 'help' },
}
export const matchOf = (inv) => MATCH[inv?.match_status] || MATCH.no_bank_match

export function pct(v, digits = 0) {
  if (v == null || !Number.isFinite(v)) return ''
  return `${(v * 100).toFixed(digits)}%`
}

// Dates are handled as YYYY-MM-DD strings and formatted in UTC, so the
// calendar day never shifts with the viewer's time zone.
export function parseDate(iso) {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d))
}

export const toIso = (date) => date.toISOString().slice(0, 10)

const fmt = (opts) => new Intl.DateTimeFormat('en-AU', { timeZone: 'UTC', ...opts })
const dShort = fmt({ day: 'numeric', month: 'short' })
const dMedium = fmt({ weekday: 'short', day: 'numeric', month: 'short' })
const dLong = fmt({ weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
const dFull = fmt({ day: 'numeric', month: 'short', year: 'numeric' })
const mShort = fmt({ month: 'short' })
const mLong = fmt({ month: 'long', year: 'numeric' })

export const dateShort = (iso) => dShort.format(parseDate(iso))
export const dateMedium = (iso) => dMedium.format(parseDate(iso))
export const dateLong = (iso) => dLong.format(parseDate(iso))
export const dateFull = (iso) => dFull.format(parseDate(iso))
export const monthShort = (iso) => mShort.format(parseDate(iso))
export const monthLong = (iso) => mLong.format(parseDate(iso))

// "2026-10-01T11:43:00+10:00" -> "11:43 am" (the time as printed on the invoice)
export function timeOf(purchasedAt) {
  const [h, m] = purchasedAt.slice(11, 16).split(':').map(Number)
  return `${((h + 11) % 12) + 1}:${String(m).padStart(2, '0')} ${h >= 12 ? 'pm' : 'am'}`
}

export function quantityText(item) {
  if (item.weight_kg != null) return `${item.weight_kg} kg`
  return item.quantity > 1 ? `${item.quantity}` : '1'
}

export function sizeText(product) {
  if (product.is_sold_by_weight) return 'per kg'
  if (product.size_value == null) return product.size_text || ''
  return `${Number(product.size_value)} ${product.size_unit}`
}
