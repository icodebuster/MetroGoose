/**
 * The arithmetic behind TotalsBlock, done in whole cents on exact decimals so it agrees with a hand calculation.
 *   totalsOf({ subtotal: 48217.35, discount: '7.5%', gstRate: 0.1, deposit: '50%' })
 *     -> { subtotal, discount, net, gst, total, deposit, balance, discountPct, depositPct, gstRate, incGst }
 * Every figure is in dollars and exact to the cent. The steps, each rounded to the cent with halves rounding away from zero:
 *   discount = subtotal x discount%            (or the amount given)
 *   net      = subtotal - discount
 *   gst      = net x gstRate                   (incGst: the GST already inside the net, net x rate / (1 + rate))
 *   total    = net + gst                       (incGst: the net itself)
 *   deposit  = total x deposit%                (or the amount given)
 *   balance  = total - deposit
 * discount and deposit: a number is an amount in dollars; a string ending in % is a percentage ('7.5%', '50%').
 * Why not plain floating point: 1.005 x 100 is 100.49999999999999 in binary, which rounds the wrong way.
 */
const SCALE = 10000000000n // ten decimal places: more than any price, rate or percentage carries
/** x as a whole number of 1e-10 units, read from its decimal digits, not its binary value. */
function dec(x) {
  const n = Number(x)
  if (!Number.isFinite(n)) return 0n
  const [i, f] = Math.abs(n).toFixed(10).split('.')
  return BigInt(i + f) * (n < 0 ? -1n : 1n)
}
/** num / den to the nearest whole number, halves away from zero. */
function divRound(num, den) {
  const neg = (num < 0n) !== (den < 0n), a = num < 0n ? -num : num, b = den < 0n ? -den : den
  const q = (2n * a + b) / (2n * b)
  return neg ? -q : q
}
const toCents = (x) => divRound(dec(x) * 100n, SCALE)
const dollars = (cents) => Number(cents) / 100
/** '7.5%' -> 7.5; anything else (a number, a numeric string, null) is an amount, so null here. */
function percent(v) {
  if (typeof v !== 'string') return null
  const m = v.trim().match(/^(-?\d+(?:\.\d+)?)\s*%$/)
  return m ? Number(m[1]) : null
}
const amount = (v) => (v == null || v === '' ? 0 : Number(String(v).replace(/[$,\s]/g, '')) || 0)

export function totalsOf({ subtotal = 0, discount = 0, gstRate = 0.1, deposit = null, incGst = false } = {}) {
  const sub = toCents(amount(subtotal))
  const dPct = percent(discount)
  const disc = dPct != null ? divRound(sub * dec(dPct), SCALE * 100n) : toCents(amount(discount))
  const net = sub - disc
  const rate = dec(Number(gstRate) || 0)
  const gst = incGst ? divRound(net * rate, SCALE + rate) : divRound(net * rate, SCALE)
  const total = incGst ? net : net + gst
  const hasDeposit = deposit != null && deposit !== ''
  const pPct = hasDeposit ? percent(deposit) : null
  const dep = !hasDeposit ? 0n : pPct != null ? divRound(total * dec(pPct), SCALE * 100n) : toCents(amount(deposit))
  return {
    subtotal: dollars(sub), discount: dollars(disc), net: dollars(net), gst: dollars(gst), total: dollars(total),
    deposit: hasDeposit ? dollars(dep) : null, balance: hasDeposit ? dollars(total - dep) : null,
    discountPct: dPct, depositPct: pPct, gstRate: Number(gstRate) || 0, incGst: !!incGst,
  }
}

/** A dollar amount rounded to the cent the same way, for rows you add up yourself. */
export const toCent = (x) => dollars(toCents(amount(x)))
