<script setup>
/**
 * Review: everything waiting for a person. AI-suggested or unrecognised transactions, products seen for the first time,
 * and receipts with no matching bank payment. Confirming a suggestion saves a rule, so it is asked only once.
 */
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'
import { useLoad } from '@/composables/useLoad'
import { categoryTone } from '@/stores/meta'
import { refreshReviewCount } from '@/stores/review'
import { useSpending } from '@/stores/spending'
import { day, dollars, signed } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'
import TransactionDrawer from '@/components/app/TransactionDrawer.vue'

const route = useRoute()
const router = useRouter()
const spending = useSpending()
const load = useLoad(() => api.get('/review'))
const d = computed(() => load.data.value)
const counts = computed(() => d.value?.counts || {})
const tab = ref('transactions')
const tabs = computed(() => [
  { key: 'transactions', label: 'Transactions', count: counts.value.transactions },
  { key: 'products', label: 'Products', count: counts.value.products },
  { key: 'receipts', label: 'Receipts', count: counts.value.receipts },
])
// open on the first tab that has something in it
let picked = false
watch(d, (v) => { if (v && !picked) { picked = true; tab.value = v.counts.transactions ? 'transactions' : v.counts.products ? 'products' : v.counts.receipts ? 'receipts' : 'transactions' } })
const refresh = () => { load.reload(); refreshReviewCount() }
const busy = ref('')

/* ---- transactions ---- */
const txnCols = [{ key: 'date', label: 'Date', nowrap: true }, { key: 'description', label: 'Description', class: 'min-w-[240px]' },
  { key: 'category', label: 'Suggested category' }, { key: 'amount', label: 'Amount', align: 'right' }]
const txnPicked = ref([])
const confirmable = computed(() => (d.value?.transactions || []).filter((t) => t.category_key !== 'uncategorised'))
async function confirmTxns(ids) {
  busy.value = 'txns'
  try {
    const r = await api.post('/review/transactions/confirm', { ids, save_rules: true })
    toast(`${r.confirmed} confirmed${r.rules_saved ? `, ${r.rules_saved} rule${r.rules_saved === 1 ? '' : 's'} saved for next time` : ''}${r.skipped ? `. ${r.skipped} still need a category` : ''}.`)
    txnPicked.value = []
    refresh()
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}
async function runAi() {
  busy.value = 'ai'
  try {
    const r = await api.post('/review/categorise')
    if (r.errors.length) toast(r.errors[0], 'error')
    else toast(`AI categorised ${r.transactions_suggested} transaction${r.transactions_suggested === 1 ? '' : 's'} and ${r.products_suggested} product${r.products_suggested === 1 ? '' : 's'}. Check them below.`)
    refresh()
    spending.reload().catch(() => {})
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}
const uncategorised = computed(() => (d.value?.transactions || []).filter((t) => t.category_key === 'uncategorised').length + (d.value?.products || []).filter((p) => p.categorised_by === 'none').length)
const openId = computed(() => (route.query.id ? Number(route.query.id) : null))
const closeTxn = () => router.replace({ query: {} })

/* ---- products ---- */
const prodCols = [{ key: 'receipt_name', label: 'Printed on the receipt' }, { key: 'standard_name', label: 'Everyday name' }, { key: 'brand', label: 'Brand' },
  { key: 'category', label: 'Category', class: 'min-w-[220px]' }, { key: 'actions', label: '', align: 'right' }]
const prodPicked = ref([])
const cats = ref([])
const edit = reactive({ open: false, id: null, receipt_name: '', standard_name: '', brand: '', category_id: null })
const catOptions = computed(() => cats.value.map((c) => ({ label: c.subcategory_name, value: c.category_id, sub: `${c.group_name} > ${c.category_name}` })))
async function editProduct(p) {
  if (!cats.value.length) { try { cats.value = await api.get('/spending/product-categories') } catch (e) { return toast(e.message, 'error') } }
  Object.assign(edit, { open: true, id: p.product_id, receipt_name: `${p.receipt_name}${p.size_text ? ' ' + p.size_text : ''}`, standard_name: p.standard_name, brand: p.brand || '', category_id: p.category_id })
}
async function saveProduct() {
  if (!edit.standard_name.trim() || !edit.category_id) return toast('Give the product an everyday name and a category.', 'error')
  busy.value = 'product'
  try {
    const r = await api.patch(`/spending/products/${edit.id}`, { standard_name: edit.standard_name.trim(), brand: edit.brand.trim() || null, category_id: edit.category_id })
    toast(r.updated > 1 ? `Saved, and applied to ${r.updated - 1} other pack size${r.updated === 2 ? '' : 's'}.` : 'Product saved.')
    edit.open = false
    refresh()
    spending.reload().catch(() => {})
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}
async function confirmProducts(ids) {
  busy.value = 'products'
  try {
    const r = await api.post('/review/products/confirm', { ids })
    toast(`${r.confirmed} product${r.confirmed === 1 ? '' : 's'} confirmed.`)
    prodPicked.value = []
    refresh()
    spending.reload().catch(() => {})
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}

/* ---- receipts ---- */
const rcCols = [{ key: 'purchase_date', label: 'Date' }, { key: 'store', label: 'Store' }, { key: 'item_count', label: 'Items', align: 'right' },
  { key: 'amount_paid', label: 'Paid', align: 'right' }, { key: 'actions', label: '', align: 'right' }]
const link = reactive({ open: false, invoice: null, candidates: [], loading: false })
async function findPayment(inv) {
  Object.assign(link, { open: true, invoice: inv, candidates: [], loading: true })
  try {
    const from = new Date(inv.purchase_date + 'T00:00:00'), to = new Date(from)
    from.setDate(from.getDate() - 2); to.setDate(to.getDate() + 10)
    const iso = (x) => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`
    const r = await api.get('/transactions', { from: iso(from), to: iso(to), flow: 'expense' })
    // same shop first, then anything of the same amount: a receipt paid on another card can show under a different name
    link.candidates = r.data.filter((t) => !t.invoice_id && !t.items_count && (t.merchant_id === inv.merchant_id || Math.abs(t.amount) === inv.amount_paid))
      .sort((a, b) => Math.abs(Math.abs(a.amount) - inv.amount_paid) - Math.abs(Math.abs(b.amount) - inv.amount_paid))
  } catch (e) { toast(e.message, 'error') } finally { link.loading = false }
}
async function linkTo(t) {
  try {
    await api.put(`/spending/invoices/${link.invoice.invoice_id}/link`, { bank_transaction_id: t.id })
    toast('Receipt linked to the bank payment.')
    link.open = false
    refresh()
    spending.reload().catch(() => {})
  } catch (e) { toast(e.message, 'error') }
}
</script>
<template>
  <DataFrame title="Review" sub="Check what was categorised automatically. Each confirmation is remembered, so the same merchant or product is not asked about again."
    :crumbs="['Data', 'Review']" :load="load" period="none">
    <template #actions>
      <Tooltip v-if="uncategorised" :text="d.ai.enabled ? 'Send everything still uncategorised to the AI. Only descriptions and product names are sent.' : 'AI is off. Add ANTHROPIC_API_KEY to the .env file and restart the API.'">
        <Btn icon="sparkles" :loading="busy === 'ai'" :disabled="!d.ai.enabled" @click="runAi">Categorise {{ uncategorised }} with AI</Btn>
      </Tooltip>
    </template>

    <Alert v-if="!d.ai.enabled" tone="blue" title="AI categorisation is off" class="mb-6">
      New merchants and products wait here as uncategorised until you set them by hand. To have them suggested automatically, add your Anthropic key as
      ANTHROPIC_API_KEY in the project .env file and restart the API.
    </Alert>

    <Tabs :items="tabs" v-model:active="tab" />

    <template v-if="tab === 'transactions'">
      <DataTable :columns="txnCols" :rows="d.transactions" check :selected-ids="txnPicked" :row-to="(r) => `/review?id=${r.id}`" @select="(ids) => (txnPicked = ids)">
        <template #toolbar>
          <Toolbar>
            <template #left><span class="text-sm text-ink-2">{{ d.transactions.length }} transaction{{ d.transactions.length === 1 ? '' : 's' }} to check. Open one to change it.</span></template>
            <template #right>
              <Btn v-if="txnPicked.length" size="sm" variant="primary" icon="check" :loading="busy === 'txns'" @click="confirmTxns(txnPicked)">Confirm {{ txnPicked.length }} selected</Btn>
              <Btn v-else-if="confirmable.length" size="sm" icon="check" :loading="busy === 'txns'" @click="confirmTxns(confirmable.map((t) => t.id))">Confirm all {{ confirmable.length }} suggestions</Btn>
            </template>
          </Toolbar>
        </template>
        <template #cell-date="{ row }">{{ day(row.date) }}<span class="block text-xs text-ink-3">{{ row.account }}</span></template>
        <template #cell-description="{ row }">
          <span class="font-medium text-ink">{{ row.merchant || row.description }}</span>
          <span class="block max-w-[420px] truncate text-xs text-ink-3">{{ row.description }}</span>
        </template>
        <template #cell-category="{ row }">
          <Badge :tone="categoryTone(row.category)" dot>{{ row.category }}</Badge>
          <Badge v-if="row.categorised_by === 'ai'" tone="violet" class="ml-2">AI{{ row.ai_confidence != null ? ` ${Math.round(row.ai_confidence * 100)}%` : '' }}</Badge>
          <span v-if="row.ai_reason" class="block max-w-[360px] truncate text-xs text-ink-3" :title="row.ai_reason">{{ row.ai_reason }}</span>
        </template>
        <template #cell-amount="{ row }"><span :class="['num font-semibold', row.amount > 0 ? 'text-emerald-700 dark:text-emerald-300' : 'text-ink']">{{ signed(row.amount) }}</span></template>
        <template #empty><EmptyState icon="check-circle" title="Every transaction is categorised" text="New merchants from the next statement will appear here." small /></template>
      </DataTable>
    </template>

    <template v-else-if="tab === 'products'">
      <DataTable :columns="prodCols" :rows="d.products.map((p) => ({ ...p, id: p.product_id }))" check :selected-ids="prodPicked" @select="(ids) => (prodPicked = ids)">
        <template #toolbar>
          <Toolbar>
            <template #left><span class="text-sm text-ink-2">{{ d.products.length }} product{{ d.products.length === 1 ? '' : 's' }} seen for the first time.</span></template>
            <template #right>
              <Btn v-if="prodPicked.length" size="sm" variant="primary" icon="check" :loading="busy === 'products'" @click="confirmProducts(prodPicked)">Confirm {{ prodPicked.length }} selected</Btn>
              <Btn v-else-if="d.products.length" size="sm" icon="check" :loading="busy === 'products'" @click="confirmProducts(d.products.map((p) => p.product_id))">Confirm all</Btn>
            </template>
          </Toolbar>
        </template>
        <template #cell-receipt_name="{ row }"><span class="font-mono text-[13px] text-ink">{{ row.receipt_name }}</span><span v-if="row.size_text" class="ml-2 text-xs text-ink-3">{{ row.size_text }}</span></template>
        <template #cell-standard_name="{ row }"><span class="font-medium text-ink">{{ row.standard_name }}</span>
          <Badge v-if="row.categorised_by === 'ai'" tone="violet" class="ml-2">AI{{ row.ai_confidence != null ? ` ${Math.round(row.ai_confidence * 100)}%` : '' }}</Badge>
          <Badge v-else-if="row.categorised_by === 'none'" tone="amber" class="ml-2">Not set</Badge></template>
        <template #cell-brand="{ row }">{{ row.brand || '-' }}</template>
        <template #cell-actions="{ row }"><Btn size="sm" icon="edit" @click.stop="editProduct(row)">Edit</Btn></template>
        <template #empty><EmptyState icon="check-circle" title="Every product has a name and category" text="Products on new receipts will appear here." small /></template>
      </DataTable>
    </template>

    <template v-else>
      <Card title="Not found in the bank" sub="Paid within the period your statements cover, but no payment of that amount exists. They may have been paid in cash or on another card, so they are not counted as spending."
        flush class="mb-6">
        <DataTable :columns="rcCols" :rows="d.receipts_no_match" bare :row-to="(r) => `/spending/invoices/${r.invoice_id}`">
          <template #cell-purchase_date="{ row }">{{ day(row.purchase_date) }}</template>
          <template #cell-amount_paid="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.amount_paid) }}</span></template>
          <template #cell-actions="{ row }"><Btn size="sm" icon="link" @click.stop.prevent="findPayment(row)">Find payment</Btn></template>
          <template #empty><EmptyState icon="check-circle" title="Every receipt has a bank payment" small /></template>
        </DataTable>
      </Card>
      <Card :title="`Awaiting a statement (${d.receipts_awaiting.length})`" sub="Newer than the bank data loaded. They count as spending now and link by themselves when the statement is uploaded."
        flush>
        <template #actions><Btn size="sm" icon="upload" to="/import">Upload statement</Btn></template>
        <DataTable :columns="rcCols.slice(0, 4)" :rows="d.receipts_awaiting" bare :row-to="(r) => `/spending/invoices/${r.invoice_id}`">
          <template #cell-purchase_date="{ row }">{{ day(row.purchase_date) }}</template>
          <template #cell-amount_paid="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.amount_paid) }}</span></template>
          <template #empty><EmptyState icon="check-circle" title="No receipts are waiting" small /></template>
        </DataTable>
      </Card>
    </template>
  </DataFrame>

  <Overlay v-if="openId" side="right" @close="closeTxn">
    <TransactionDrawer :id="openId" @close="closeTxn" @changed="refresh" />
  </Overlay>

  <Overlay v-if="edit.open" @close="edit.open = false">
    <Modal title="Product" :sub="edit.receipt_name" icon="package" @close="edit.open = false">
      <FormGrid :cols="2">
        <Field label="Everyday name" req hint="Generic, without brand or size: Greek yoghurt."><TextInput v-model="edit.standard_name" /></Field>
        <Field label="Brand" opt hint="Leave empty for fresh produce."><TextInput v-model="edit.brand" placeholder="Coles" /></Field>
        <Field label="Category" req span="all"><SelectInput v-model="edit.category_id" :options="catOptions" placeholder="Pick a category" /></Field>
      </FormGrid>
      <p class="mt-3 text-xs text-ink-3">The same printed name in other pack sizes gets the same answer.</p>
      <template #footer>
        <Btn variant="ghost" @click="edit.open = false">Cancel</Btn>
        <Btn variant="primary" icon="check" :loading="busy === 'product'" @click="saveProduct">Save product</Btn>
      </template>
    </Modal>
  </Overlay>

  <Overlay v-if="link.open" @close="link.open = false">
    <Modal title="Find the bank payment" :sub="link.invoice ? `${link.invoice.store}, ${day(link.invoice.purchase_date)}, ${dollars(link.invoice.amount_paid)}` : ''" icon="link" size="lg" @close="link.open = false">
      <Skeleton v-if="link.loading" :lines="4" />
      <EmptyState v-else-if="!link.candidates.length" icon="search" title="No likely payment found"
        text="No unlinked payment to this shop, or of this amount, in the days around the purchase. It was probably paid in cash or on a card that is not loaded." small />
      <ul v-else class="divide-y divide-line rounded-lg border border-line">
        <li v-for="t in link.candidates" :key="t.id" class="flex flex-wrap items-center justify-between gap-3 px-3 py-2">
          <span class="min-w-0"><span class="font-medium text-ink">{{ t.merchant || t.description }}</span>
            <span class="block truncate text-xs text-ink-3">{{ day(t.date) }} - {{ t.account }} - {{ t.description }}</span></span>
          <span class="flex shrink-0 items-center gap-3"><span class="num font-semibold text-ink">{{ dollars(Math.abs(t.amount)) }}</span>
            <Badge v-if="Math.abs(t.amount) === link.invoice.amount_paid" tone="green">Same amount</Badge>
            <Btn size="sm" variant="primary" @click="linkTo(t)">Link</Btn></span>
        </li>
      </ul>
      <template #footer><Btn variant="ghost" @click="link.open = false">Close</Btn></template>
    </Modal>
  </Overlay>
</template>
