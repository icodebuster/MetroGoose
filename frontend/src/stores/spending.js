import { computed, reactive, ref, shallowRef } from 'vue'
import { api } from '@/lib/api'
import { groupBy, scopeData } from '@/lib/spending/analytics'

/**
 * The Coles receipt dataset, loaded once from GET /api/spending/dataset and shared by the spending pages.
 * It has the tables as rows (members, retailers, stores, categories, products, invoices, invoice_items, invoice_discounts);
 * buildIndexes() joins them so pages can read item.product, item.category, item.invoice, invoice.store and invoice.member.
 *   const { db, scope, status, error, load, reload, filters, resetFilters } = useSpending()
 * scope is { invoices, items } after the shared filters; it is empty until the dataset has loaded, so pages can compute from it safely.
 * Call reload() after an import or after a product is recategorised.
 */
const status = ref('idle') // idle | loading | ready | error
const error = ref(null)
const db = shallowRef(null)

export function buildIndexes(raw) {
  const byId = (rows, key) => new Map((rows || []).map((r) => [r[key], r]))
  const members = byId(raw.members, 'member_id')
  const stores = byId(raw.stores, 'store_id')
  const categories = byId(raw.categories, 'category_id')
  const OTHER = { category_id: null, group_name: 'Other', category_name: 'Other', subcategory_name: 'Other', is_essential: false, sort_order: 9999 }

  const products = (raw.products || []).map((p) => ({ ...p, category: categories.get(p.category_id) || OTHER }))
  const productById = byId(products, 'product_id')

  const invoices = (raw.invoices || [])
    .map((inv) => ({
      ...inv,
      store: stores.get(inv.store_id) || { store_id: inv.store_id, store_name: 'Unknown store', store_name_printed: '', store_number: '', suburb: '' },
      member: members.get(inv.member_id) || { member_id: inv.member_id, display_name: 'Unknown' },
      match_status: inv.match_status || (inv.bank_transaction_id ? 'linked' : 'no_bank_match'),
    }))
    .sort((a, b) => a.purchased_at.localeCompare(b.purchased_at))
  const invoiceById = byId(invoices, 'invoice_id')

  // An item whose invoice or product is missing cannot be shown, so it is left out instead of breaking a page.
  const items = (raw.invoice_items || [])
    .map((it) => {
      const product = productById.get(it.product_id)
      return { ...it, product, category: product?.category, invoice: invoiceById.get(it.invoice_id) }
    })
    .filter((it) => it.product && it.invoice)

  return {
    meta: raw.meta || {},
    members: raw.members || [],
    retailers: raw.retailers || [],
    stores: raw.stores || [],
    categories: raw.categories || [],
    products,
    productById,
    invoices,
    invoiceById,
    items,
    itemsByInvoice: groupBy(items, (i) => i.invoice_id),
    discountsByInvoice: groupBy(raw.invoice_discounts || [], (d) => d.invoice_id),
  }
}

let pending = null
async function fetchDataset() {
  const had = !!db.value
  status.value = had ? 'ready' : 'loading'
  error.value = null
  try {
    db.value = buildIndexes(await api.get('/spending/dataset'))
    status.value = 'ready'
  } catch (e) {
    error.value = e
    status.value = had ? 'ready' : 'error' // a failed refresh keeps what is already on screen
    if (had) throw e
  } finally {
    pending = null
  }
}
/** Load once; later calls reuse the cached dataset. */
function load() {
  if (status.value === 'ready') return Promise.resolve()
  return pending || (pending = fetchDataset())
}
/** Fetch again and replace the cache. Rejects when a refresh fails, so the caller can say so. */
function reload() {
  return pending || (pending = fetchDataset())
}

/** Filters shared by every spending page, so they all show the same slice. range is [fromISO, toISO] or null. */
export const spendingFilters = reactive({ range: null, memberId: null, storeId: null, group: null })
export function resetSpendingFilters() {
  Object.assign(spendingFilters, { range: null, memberId: null, storeId: null, group: null })
}

export const isFiltered = computed(() => !!spendingFilters.range || spendingFilters.memberId != null && spendingFilters.memberId !== '' || spendingFilters.storeId != null && spendingFilters.storeId !== '' || !!spendingFilters.group)

const EMPTY = { invoices: [], items: [] }
const scope = computed(() => (db.value ? scopeData(db.value, spendingFilters) : EMPTY))

export const useSpending = () => ({ db, scope, status, error, load, reload, filters: spendingFilters, resetFilters: resetSpendingFilters, isFiltered })
