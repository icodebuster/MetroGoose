<script setup>
/** Every Coles invoice in the filtered period: search by store or product, view by bank match, sort, export, and open the receipt PDF. */
import { computed } from 'vue'
import { useTable } from '@/composables/useTable'
import { useSpending } from '@/stores/spending'
import { groupBy, round2, sum, unitsOf } from '@/lib/spending/analytics'
import { dateMedium, matchOf, money, timeOf } from '@/lib/spending/format'
import { pdfFile, viewFiles } from '@/lib/ui'
import SpendingFrame from './_parts/SpendingFrame.vue'

const { scope, filters, resetFilters } = useSpending()
const itemsByInvoice = computed(() => groupBy(scope.value.items, (i) => i.invoice_id))

// One plain row per invoice. Totals come from the item lines, so a category-group filter shows what was spent on that group.
const rows = computed(() => scope.value.invoices.map((inv) => {
  const items = itemsByInvoice.value.get(inv.invoice_id) || []
  return {
    id: inv.invoice_id,
    inv,
    date: inv.purchased_at,
    store: inv.store.store_name,
    person: inv.member.display_name,
    units: sum(items, unitsOf),
    saved: round2(sum(items, (i) => i.discount_amount)),
    spent: round2(sum(items, (i) => i.net_amount)),
    paid: inv.amount_paid,
    status: inv.match_status,
    text: `${inv.store.store_name} ${inv.member.display_name} ${items.map((i) => `${i.product.standard_name} ${i.receipt_text} ${i.product.brand || ''}`).join(' ')}`,
  }
}))

const t = useTable({
  key: '/spending/invoices',
  rows: () => rows.value,
  columns: [
    { key: 'date', label: 'Date', sort: (r) => r.date, nowrap: true, csv: (r) => r.inv.purchase_date },
    { key: 'store', label: 'Store', sort: true, class: 'min-w-[180px]' },
    { key: 'person', label: 'Person', sort: true },
    { key: 'units', label: 'Items', align: 'right', sort: true },
    { key: 'saved', label: 'Saved', align: 'right', sort: true },
    { key: 'spent', label: 'Total', align: 'right', sort: true },
    { key: 'paid', label: 'Paid', align: 'right', sort: true },
    { key: 'status', label: 'Bank', sort: (r) => matchOf(r.inv).label, csv: (r) => matchOf(r.inv).label },
    { key: 'file', label: 'Receipt', align: 'right', nowrap: true, csv: (r) => r.inv.source_file_name || '' },
  ],
  search: (r) => r.text,
  views: [
    { key: 'all', label: 'All invoices', match: () => true },
    { key: 'linked', label: 'Linked to bank', match: (r) => r.status === 'linked' },
    { key: 'awaiting', label: 'Awaiting statement', match: (r) => r.status === 'awaiting_statement' },
    { key: 'unmatched', label: 'Not found in bank', match: (r) => r.status === 'no_bank_match' },
  ],
  sort: { key: 'date', dir: 'desc' },
  pageSize: 25,
})

const shown = computed(() => t.rows.value)
const totals = computed(() => ({
  count: shown.value.length,
  units: sum(shown.value, (r) => r.units),
  spent: sum(shown.value, (r) => r.spent),
  saved: sum(shown.value, (r) => r.saved),
  paid: sum(shown.value, (r) => r.paid),
}))
function clearAll() { t.clearFilters(); t.setView('all'); resetFilters() }
// The viewer opens on this receipt and steps through the others listed, in the order shown.
function viewReceipt(row) {
  const withFile = shown.value.filter((r) => r.inv.document_id)
  viewFiles(withFile.map((r) => pdfFile(r.inv.document_id, r.inv.source_file_name, `${dateMedium(r.inv.purchase_date)}, ${r.store}, ${money(r.paid)}`)), withFile.indexOf(row))
}
</script>
<template>
  <SpendingFrame title="Invoices" sub="One row per Coles receipt. Open one to see every item, the deals on it and its bank transaction." :crumbs="[['Coles spending', '/spending'], 'Invoices']">
    <template #actions><Btn icon="upload" to="/import">Import receipts</Btn></template>

    <section aria-label="Totals for the invoices shown" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Invoices" :value="String(totals.count)" :hint="`${totals.units} items`" />
      <StatTile :label="filters.group ? `Spent on ${filters.group}` : 'Total'" :value="money(totals.spent)" />
      <StatTile label="Saved with deals" :value="money(totals.saved)" />
      <StatTile label="Paid by card or cash" :value="money(totals.paid)" :hint="filters.group ? 'Whole invoices, not only this group' : 'After Flybuys points'" />
    </section>

    <div class="mb-3"><ViewChips :table="t" /></div>
    <DataTable :columns="t.columns.value" :rows="t.pageRows.value" :row-to="(r) => `/spending/invoices/${r.id}`" @sort="t.setSort">
      <template #toolbar>
        <Toolbar v-model:q="t.q.value" search="Store or product, like milk">
          <template #right><TableControls :table="t" export-name="coles-invoices" /></template>
        </Toolbar>
      </template>
      <template #cell-date="{ row }">
        <RouterLink :to="`/spending/invoices/${row.id}`" class="font-semibold text-ink outline-none hover:underline focus-visible:underline" @click.stop>{{ dateMedium(row.inv.purchase_date) }}</RouterLink>
        <span class="ml-2 text-ink-3">{{ timeOf(row.inv.purchased_at) }}</span>
      </template>
      <template #cell-saved="{ row }"><span v-if="row.saved" class="text-emerald-700 dark:text-emerald-300">{{ money(row.saved) }}</span></template>
      <template #cell-spent="{ row }"><span class="font-semibold text-ink">{{ money(row.spent) }}</span></template>
      <template #cell-paid="{ row }">
        {{ money(row.paid) }}
        <span v-if="row.inv.flybuys_redeemed" class="block text-xs text-ink-3">+ {{ money(row.inv.flybuys_redeemed) }} Flybuys</span>
      </template>
      <template #cell-status="{ row }"><Badge :tone="matchOf(row.inv).tone" dot>{{ matchOf(row.inv).label }}</Badge></template>
      <template #cell-file="{ row }">
        <Btn v-if="row.inv.document_id" size="sm" variant="ghost" icon="eye" :title="`View the receipt PDF for ${dateMedium(row.inv.purchase_date)}`" @click.stop="viewReceipt(row)">View</Btn>
      </template>
      <template #empty>
        <EmptyState icon="search" title="No invoices match" text="Try another product name, or clear the search and filters.">
          <template #actions><Btn icon="x" @click="clearAll">Clear search and filters</Btn></template>
        </EmptyState>
      </template>
      <template #footer><Pager :table="t" /></template>
    </DataTable>
  </SpendingFrame>
</template>
