/** Formatting helpers. Return plain strings; templates decide styling. */
export const money = (n, dp = 0) =>
  n == null || n === '' ? '-' : (n < 0 ? '-' : '') + '$' + Math.abs(n).toLocaleString('en-AU', { minimumFractionDigits: dp, maximumFractionDigits: dp })
export const moneyShort = (n) => {
  if (n == null) return '-'
  const a = Math.abs(n)
  if (a >= 1e6) return '$' + (n / 1e6).toFixed(2).replace(/\.?0+$/, '') + 'M'
  if (a >= 1e3) return '$' + Math.round(n / 1e3) + 'K'
  return money(n)
}
export const pct = (n, dp = 0) => (n == null ? '-' : n.toFixed(dp) + '%')
export const initials = (n) =>
  String(n).replace(/[^A-Za-z0-9 ]/g, '').split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase() || '?'
