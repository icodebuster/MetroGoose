<script setup>
/**
 * A list of money movements (bank rows, items of a broken-down payment, receipts awaiting a statement) as a searchable table.
 * <EntryTable :rows="data.rows" table-key="/expenses/category" export-name="household" />
 * rows: entries from the API ({ id, source, txn_id, invoice_id, date, account, description, merchant, amount, category, subcategory, nature, provisional }).
 * A bank row or item opens its transaction; a receipt opens the receipt. hide: column keys to leave out, e.g. ['category'].
 */
import { computed } from 'vue'
import { useTable } from '@/composables/useTable'
import { day, signed, NATURE_LABEL } from '@/lib/money'

const props = defineProps({ rows: { type: Array, required: true }, tableKey: { type: String, required: true }, exportName: { type: String, default: 'entries' },
  hide: { type: Array, default: () => [] }, pageSize: { type: Number, default: 25 }, title: String })

const all = [
  { key: 'date', label: 'Date', sort: (r) => r.date, nowrap: true },
  { key: 'description', label: 'Description', sort: true, class: 'min-w-[220px]' },
  { key: 'merchant', label: 'Merchant', sort: true },
  { key: 'category', label: 'Category', sort: true },
  { key: 'account', label: 'Account', sort: true },
  { key: 'amount', label: 'Amount', align: 'right', sort: true },
]
const t = useTable({
  key: props.tableKey,
  rows: () => props.rows,
  columns: all.filter((c) => !props.hide.includes(c.key)),
  search: (r) => `${r.description} ${r.merchant} ${r.category} ${r.subcategory} ${r.account}`,
  sort: { key: 'date', dir: 'desc' },
  pageSize: props.pageSize,
})
const linkOf = (r) => (r.txn_id ? `/transactions?id=${r.txn_id}` : r.invoice_id ? `/spending/invoices/${r.invoice_id}` : null)
const total = computed(() => t.rows.value.reduce((a, r) => a + r.amount, 0))
</script>
<template>
  <DataTable :columns="t.columns.value" :rows="t.pageRows.value" :row-to="linkOf" @sort="t.setSort">
    <template #toolbar>
      <Toolbar v-model:q="t.q.value" search="Search description, merchant or category">
        <template #left><span v-if="title" class="text-sm font-semibold text-ink">{{ title }}</span></template>
        <template #right>
          <span class="num hidden text-sm text-ink-3 sm:inline">{{ t.rows.value.length }} rows, {{ signed(total) }}</span>
          <TableControls :table="t" :export-name="exportName" />
        </template>
      </Toolbar>
    </template>
    <template #cell-date="{ row }">{{ day(row.date) }}</template>
    <template #cell-description="{ row }">
      <span class="text-ink">{{ row.description }}</span>
      <Badge v-if="row.source === 'item'" tone="violet" class="ml-2">Item</Badge>
      <Badge v-if="row.provisional" tone="amber" class="ml-2">Awaiting statement</Badge>
    </template>
    <template #cell-category="{ row }">
      <span class="text-ink-2">{{ row.category }}</span>
      <span v-if="row.subcategory && row.subcategory !== row.merchant" class="block text-xs text-ink-3">{{ row.subcategory }}</span>
      <span v-else-if="row.nature === 'one_time'" class="block text-xs text-ink-3">{{ NATURE_LABEL.one_time }}</span>
    </template>
    <template #cell-amount="{ row }"><span :class="['num font-semibold', row.amount > 0 ? 'text-emerald-700 dark:text-emerald-300' : 'text-ink']">{{ signed(row.amount) }}</span></template>
    <template #empty><EmptyState icon="search" title="Nothing matches" text="Try a different search, or widen the period at the top of the page." small /></template>
    <template #footer><Pager :table="t" /></template>
  </DataTable>
</template>
