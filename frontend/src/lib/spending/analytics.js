/** Totals and breakdowns for the Coles spending pages, worked out in the browser from the dataset (stores/spending.js). */
import { dateShort, monthLong, monthShort, parseDate, toIso } from './format'

export const round2 = (v) => Math.round(v * 100) / 100
export const sum = (rows, fn) => rows.reduce((total, r) => total + (fn(r) || 0), 0)

export function groupBy(rows, keyFn) {
  const map = new Map()
  for (const r of rows) {
    const k = keyFn(r)
    if (!map.has(k)) map.set(k, [])
    map.get(k).push(r)
  }
  return map
}

export const unitsOf = (item) => (item.weight_kg != null ? 1 : item.quantity)

// Shelf price per unit: price each, or price per kg for weighed items.
export const unitPriceOf = (item) => (item.weight_kg != null ? item.price_per_kg : item.unit_price)

export function inRange(dateIso, range) {
  if (!range) return true
  if (range.from && dateIso < range.from) return false
  if (range.to && dateIso > range.to) return false
  return true
}

// Apply the shared filters ({ range: [from, to] | null, memberId, storeId, group }). Spending is always summed
// from item net amounts, so a category-group filter gives correct totals too.
export function scopeData(db, filters) {
  const range = Array.isArray(filters.range) ? { from: filters.range[0], to: filters.range[1] } : null
  const invoicesInScope = db.invoices.filter(
    (inv) =>
      inRange(inv.purchase_date, range) &&
      (filters.memberId == null || filters.memberId === '' || inv.member_id === filters.memberId) &&
      (filters.storeId == null || filters.storeId === '' || inv.store_id === filters.storeId),
  )
  const ids = new Set(invoicesInScope.map((i) => i.invoice_id))
  const items = db.items.filter(
    (it) => ids.has(it.invoice_id) && (!filters.group || it.category.group_name === filters.group),
  )
  const withItems = new Set(items.map((i) => i.invoice_id))
  const invoices = filters.group ? invoicesInScope.filter((inv) => withItems.has(inv.invoice_id)) : invoicesInScope
  return { invoices, items }
}

export function weekStart(iso) {
  const d = parseDate(iso)
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7)) // back to Monday
  return toIso(d)
}

// Spending per week or month, with empty periods included as zero.
export function spendByPeriod(items, granularity = 'week') {
  if (!items.length) return []
  const keyOf = granularity === 'month' ? (iso) => `${iso.slice(0, 7)}-01` : weekStart
  const totals = new Map()
  let first = null
  let last = null
  for (const it of items) {
    const date = it.invoice.purchase_date
    const k = keyOf(date)
    totals.set(k, (totals.get(k) || 0) + it.net_amount)
    if (!first || date < first) first = date
    if (!last || date > last) last = date
  }
  const out = []
  const cursor = parseDate(keyOf(first))
  const end = parseDate(keyOf(last))
  while (cursor <= end) {
    const k = toIso(cursor)
    out.push({
      key: k,
      value: round2(totals.get(k) || 0),
      label: granularity === 'month' ? monthShort(k) : dateShort(k),
      detail: granularity === 'month' ? monthLong(k) : `Week of ${dateShort(k)}`,
    })
    if (granularity === 'month') cursor.setUTCMonth(cursor.getUTCMonth() + 1)
    else cursor.setUTCDate(cursor.getUTCDate() + 7)
  }
  return out
}

// Total net spend per key, largest first, with each row's share of the total.
export function breakdown(items, keyFn, labelFn = keyFn) {
  const total = sum(items, (i) => i.net_amount)
  const map = new Map()
  for (const it of items) {
    const key = keyFn(it)
    const row = map.get(key) || { key, label: labelFn(it), value: 0, count: 0, units: 0, discount: 0 }
    row.value += it.net_amount
    row.discount += it.discount_amount
    row.count += 1
    row.units += unitsOf(it)
    map.set(key, row)
  }
  return [...map.values()]
    .map((r) => ({ ...r, value: round2(r.value), discount: round2(r.discount), share: total ? r.value / total : 0 }))
    .sort((a, b) => b.value - a.value)
}

// Per-product (or per everyday name) totals, in date order so "last price" is the latest.
export function productStats(items, mode = 'product') {
  const map = new Map()
  const ordered = [...items].sort((a, b) => a.invoice.purchased_at.localeCompare(b.invoice.purchased_at))
  for (const it of ordered) {
    const p = it.product
    const key = mode === 'name' ? `name:${p.standard_name}` : `product:${p.product_id}`
    let row = map.get(key)
    if (!row) {
      row = {
        key,
        mode,
        name: p.standard_name,
        product: p,
        category: p.category,
        products: new Map(),
        brands: new Set(),
        times: 0,
        units: 0,
        spent: 0,
        discount: 0,
        lastDate: null,
        lastPrice: null,
        items: [],
      }
      map.set(key, row)
    }
    row.products.set(p.product_id, p)
    if (p.brand) row.brands.add(p.brand)
    row.times += 1
    row.units += unitsOf(it)
    row.spent += it.net_amount
    row.discount += it.discount_amount
    row.lastDate = it.invoice.purchase_date
    row.lastPrice = unitPriceOf(it)
    row.items.push(it)
  }
  return [...map.values()].map((r) => ({
    ...r,
    spent: round2(r.spent),
    discount: round2(r.discount),
    products: [...r.products.values()],
    brands: [...r.brands],
  }))
}
