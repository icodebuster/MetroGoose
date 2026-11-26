<script setup>
/** One Coles invoice: every item line (as printed or grouped by category), totals, deals, its bank match, the receipt details and the original PDF. */
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useSpending } from '@/stores/spending'
import { round2, sum, unitsOf } from '@/lib/spending/analytics'
import { dateLong, dateMedium, matchOf, money, sizeText, timeOf } from '@/lib/spending/format'
import { pdfFile, viewFiles } from '@/lib/ui'
import SpendingFrame from './_parts/SpendingFrame.vue'

const route = useRoute()
const { db } = useSpending()

const inv = computed(() => db.value?.invoiceById.get(Number(route.params.id)) || null)
const items = computed(() => (inv.value ? db.value.itemsByInvoice.get(inv.value.invoice_id) || [] : []))
const viewReceipt = () => viewFiles([pdfFile(inv.value.document_id, inv.value.source_file_name, `${dateLong(inv.value.purchase_date)}, ${inv.value.store.store_name}`)])
const discounts = computed(() => (inv.value ? db.value.discountsByInvoice.get(inv.value.invoice_id) || [] : []))
const units = computed(() => sum(items.value, unitsOf))
const match = computed(() => matchOf(inv.value))

const view = ref('printed')
const COLS = [
  { key: 'item', label: 'Item', class: 'min-w-[170px] sm:min-w-[220px]' },
  { key: 'category', label: 'Category', class: 'max-md:hidden' },
  { key: 'price', label: 'Price', align: 'right' },
  { key: 'discount', label: 'Discount', align: 'right', class: 'max-sm:hidden' },
  { key: 'paid', label: 'Paid', align: 'right' },
]
const rows = computed(() => {
  const line = (it) => ({ id: it.invoice_item_id, it })
  if (view.value === 'printed') return items.value.map(line)
  const groups = new Map()
  for (const it of items.value) {
    const g = groups.get(it.category.category_name) || { name: it.category.category_name, items: [], total: 0 }
    g.items.push(it)
    g.total = round2(g.total + it.net_amount)
    groups.set(g.name, g)
  }
  return [...groups.values()].sort((a, b) => b.total - a.total).flatMap((g) => [{ _group: g.name, total: g.total }, ...g.items.map(line)])
})

const position = computed(() => (inv.value ? db.value.invoices.findIndex((i) => i.invoice_id === inv.value.invoice_id) : -1))
const prev = computed(() => (position.value > 0 ? db.value.invoices[position.value - 1] : null))
const next = computed(() => (position.value >= 0 ? db.value.invoices[position.value + 1] || null : null))

function priceText(it) {
  if (it.weight_kg != null) return `${it.weight_kg} kg @ ${money(it.price_per_kg)}/kg`
  if (it.quantity > 1) return `${it.quantity} @ ${money(it.unit_price)}`
  return money(it.unit_price)
}
const brandLine = (p) => [p.brand, sizeText(p)].filter(Boolean).join(', ')
const namesFor = (d, joiner) => items.value.filter((i) => (d.invoice_item_ids || []).includes(i.invoice_item_id)).map((i) => i.product.standard_name).join(joiner) || 'the item above it'

const title = computed(() => (inv.value ? dateLong(inv.value.purchase_date) : 'Invoice'))
const sub = computed(() => (inv.value ? `${timeOf(inv.value.purchased_at)} at ${inv.value.store.store_name}${inv.value.store.suburb ? ', ' + inv.value.store.suburb : ''}. Invoice under ${inv.value.member.display_name}.` : ''))
const crumbs = computed(() => [['Coles spending', '/spending'], ['Invoices', '/spending/invoices'], inv.value ? dateMedium(inv.value.purchase_date) : 'Not found'])
const MATCH_TEXT = {
  linked: 'This receipt is matched to the card payment on the bank statement, so it is counted once.',
  awaiting_statement: 'The bank statement that covers this date is not imported yet. Until then the receipt counts as provisional spending.',
  no_bank_match: 'No bank transaction has this amount within a few days of the receipt. It may have been paid in cash or from another account.',
}
</script>
<template>
  <SpendingFrame :title="title" :sub="sub" :crumbs="crumbs" :filters="false">
    <template v-if="inv" #badges><Badge :tone="match.tone" :icon="match.icon">{{ match.label }}</Badge></template>
    <template v-if="inv" #actions>
      <Btn v-if="inv.document_id" icon="eye" @click="viewReceipt">View receipt</Btn>
      <Btn v-if="prev" icon="chevron-left" :to="`/spending/invoices/${prev.invoice_id}`" :title="`Previous invoice: ${dateMedium(prev.purchase_date)}`"><span class="max-sm:hidden">{{ dateMedium(prev.purchase_date) }}</span></Btn>
      <Btn v-if="next" icon-right="chevron-right" :to="`/spending/invoices/${next.invoice_id}`" :title="`Next invoice: ${dateMedium(next.purchase_date)}`"><span class="max-sm:hidden">{{ dateMedium(next.purchase_date) }}</span><span class="sm:hidden">Next</span></Btn>
    </template>

    <Card v-if="!inv">
      <EmptyState icon="quote" title="That invoice is not in the data" text="It may have been removed, or the link may be wrong.">
        <template #actions><Btn variant="primary" to="/spending/invoices">Back to all invoices</Btn></template>
      </EmptyState>
    </Card>

    <div v-else class="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
      <Card :title="`${items.length} lines, ${units} items`" flush bordered>
        <template #actions><Segmented v-model="view" :items="[{ key: 'printed', label: 'As printed' }, { key: 'category', label: 'By category' }]" size="sm" /></template>
        <DataTable :columns="COLS" :rows="rows" bare compact>
          <template #group="{ row }">
            <div class="flex items-center justify-between gap-3"><span>{{ row._group }}</span><span class="num">{{ money(row.total) }}</span></div>
          </template>
          <template #cell-item="{ row }">
            <div class="flex flex-wrap items-baseline gap-x-2">
              <span class="font-semibold text-ink">{{ row.it.product.standard_name }}</span>
              <span class="text-ink-3">{{ brandLine(row.it.product) }}</span>
            </div>
            <div class="mt-0.5 flex flex-wrap items-center gap-1.5">
              <span class="font-mono text-xs text-ink-3">{{ row.it.receipt_text }}</span>
              <Badge v-if="row.it.is_on_special" tone="amber" size="sm">Special</Badge>
              <Badge v-if="row.it.is_gst_applicable" size="sm" outline>GST</Badge>
            </div>
          </template>
          <template #cell-category="{ row }"><span class="text-ink-3">{{ row.it.category.subcategory_name }}</span></template>
          <template #cell-price="{ row }">{{ priceText(row.it) }}</template>
          <template #cell-discount="{ row }">
            <template v-if="row.it.discount_amount">
              <span class="text-emerald-700 dark:text-emerald-300">-{{ money(row.it.discount_amount) }}</span>
              <span v-if="row.it.discount_pct != null" class="block text-xs text-ink-3">{{ row.it.discount_pct }}% off</span>
            </template>
          </template>
          <template #cell-paid="{ row }"><span class="font-semibold text-ink">{{ money(row.it.net_amount) }}</span></template>
          <template #empty><EmptyState icon="quote" title="No item lines on this invoice" small /></template>
        </DataTable>
      </Card>

      <aside class="flex flex-col gap-4 lg:sticky lg:top-[84px]">
        <Card title="Totals" tight>
          <KeyValueList>
            <KeyValue label="Items before discounts"><span class="num">{{ money(inv.subtotal_amount) }}</span></KeyValue>
            <KeyValue v-if="inv.discount_amount" label="Deal discounts"><span class="num text-emerald-700 dark:text-emerald-300">-{{ money(inv.discount_amount) }}</span></KeyValue>
            <KeyValue label="Total"><span class="num text-base font-semibold">{{ money(inv.total_amount) }}</span></KeyValue>
            <KeyValue v-if="inv.flybuys_redeemed" label="Flybuys points used"><span class="num">-{{ money(inv.flybuys_redeemed) }}</span></KeyValue>
            <KeyValue :label="`Paid by ${String(inv.payment_method || 'card').toLowerCase()}`"><span class="num font-semibold">{{ money(inv.amount_paid) }}</span></KeyValue>
            <KeyValue label="GST included"><span class="num">{{ money(inv.gst_amount) }}</span></KeyValue>
            <KeyValue v-if="inv.total_savings != null" label="Total savings, as printed"><span class="num">{{ money(inv.total_savings) }}</span></KeyValue>
          </KeyValueList>
        </Card>

        <Card title="Bank" tight>
          <template #actions><Badge :tone="match.tone" dot>{{ match.label }}</Badge></template>
          <p class="text-[13.5px] text-ink-3">{{ MATCH_TEXT[inv.match_status] || MATCH_TEXT.no_bank_match }}</p>
          <Btn v-if="inv.bank_transaction_id" class="mt-3" size="sm" icon="link" :to="`/transactions?id=${inv.bank_transaction_id}`">View the bank transaction</Btn>
          <Btn v-else-if="inv.match_status === 'awaiting_statement'" class="mt-3" size="sm" icon="upload" to="/import">Import a statement</Btn>
        </Card>

        <Card v-if="discounts.length" title="Deals on this invoice" tight>
          <ul class="flex flex-col gap-3 text-[13.5px]">
            <li v-for="d in discounts" :key="d.invoice_discount_id">
              <div class="flex justify-between gap-3">
                <span class="font-mono text-xs text-ink-2">{{ d.description }}</span>
                <span class="num shrink-0 text-emerald-700 dark:text-emerald-300">-{{ money(d.amount) }}</span>
              </div>
              <p class="mt-0.5 text-xs text-ink-3">
                <template v-if="d.allocation === 'deal_match'">Applied to {{ namesFor(d, ' and ') }}.</template>
                <template v-else>No deal price is printed, so it is given to {{ namesFor(d, ', ') }} (the item above it).</template>
              </p>
            </li>
          </ul>
        </Card>

        <Card title="Invoice details" tight>
          <KeyValueList>
            <KeyValue label="Invoice number"><span class="break-all font-mono text-xs">{{ inv.invoice_number || '-' }}</span></KeyValue>
            <KeyValue label="Register / receipt"><span class="num">{{ inv.register_no }} / {{ inv.receipt_no }}</span></KeyValue>
            <KeyValue label="Store">{{ inv.store.store_name_printed || inv.store.store_name }}<template v-if="inv.store.store_number"> ({{ inv.store.store_number }})</template></KeyValue>
            <KeyValue label="Bought" :value="inv.channel" />
            <KeyValue label="File">
              <TextLink v-if="inv.document_id" @click="viewReceipt"><span class="break-all font-mono text-xs">{{ inv.source_file_name || 'Receipt PDF' }}</span></TextLink>
              <span v-else class="break-all font-mono text-xs">{{ inv.source_file_name || '-' }}</span>
            </KeyValue>
          </KeyValueList>
        </Card>
      </aside>
    </div>
  </SpendingFrame>
</template>
