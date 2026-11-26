<script setup>
/**
 * Every bank transaction. Search, filter and sort; open a row to recategorise it, save a rule for the merchant,
 * or break the payment down into the things bought. /transactions?id=12 opens that transaction directly.
 */
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { usePeriod } from '@/stores/period'
import { meta, categoryTone } from '@/stores/meta'
import { day, dollars, signed, FLOW_LABEL, NATURE_LABEL } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'
import TransactionDrawer from '@/components/app/TransactionDrawer.vue'

const route = useRoute()
const router = useRouter()
const { params } = usePeriod()
const load = useLoad(() => api.get('/transactions', params.value), { watch: params })
const rows = computed(() => load.data.value?.data || [])

const t = useTable({
  key: '/transactions',
  rows: () => rows.value,
  columns: [
    { key: 'date', label: 'Date', sort: (r) => r.date, nowrap: true },
    { key: 'description', label: 'Description', sort: true, class: 'min-w-[240px]' },
    { key: 'category', label: 'Category', sort: true },
    { key: 'account', label: 'Account', sort: true },
    { key: 'amount', label: 'Amount', align: 'right', sort: true },
    { key: 'balance', label: 'Balance', align: 'right', sort: true },
  ],
  search: (r) => `${r.description} ${r.merchant || ''} ${r.category} ${r.subcategory || ''} ${r.note || ''}`,
  views: [
    { key: 'all', label: 'All', match: () => true },
    { key: 'in', label: 'Money in', match: (r) => r.amount > 0 && r.flow !== 'transfer' },
    { key: 'out', label: 'Money out', match: (r) => r.amount < 0 && r.flow !== 'transfer' },
    { key: 'review', label: 'Needs review', match: (r) => r.review_status === 'needs_review' },
    { key: 'items', label: 'Broken down', match: (r) => r.items_count > 0 },
    { key: 'receipt', label: 'Receipt linked', match: (r) => !!r.invoice_id },
    { key: 'transfers', label: 'Internal transfers', match: (r) => r.flow === 'transfer' },
  ],
  filters: {
    category: { label: 'Category', options: () => [...new Set(rows.value.map((r) => r.category))].sort(), match: (r, v) => r.category === v },
    nature: { label: 'Kind', options: Object.values(NATURE_LABEL), match: (r, v) => NATURE_LABEL[r.nature] === v },
    flow: { label: 'Type', options: Object.values(FLOW_LABEL), match: (r, v) => FLOW_LABEL[r.flow] === v },
  },
  sort: { key: 'date', dir: 'desc' },
  pageSize: 50,
})
const shown = computed(() => t.rows.value)
const sums = computed(() => {
  let i = 0, o = 0
  for (const r of shown.value) { if (r.flow === 'transfer') continue; if (r.amount > 0) i += r.amount; else o -= r.amount }
  return { in: i, out: o }
})
const openId = computed(() => (route.query.id ? Number(route.query.id) : null))
const close = () => router.replace({ query: { ...route.query, id: undefined } })
</script>
<template>
  <DataFrame title="Transactions" sub="Every row from the bank statements. Open one to change its category or list what was bought." :crumbs="['Money', 'Transactions']" :load="load">
    <template #actions><Btn icon="upload" to="/import">Import statement</Btn></template>

    <section aria-label="Totals for the rows shown" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Rows shown" :value="String(shown.length)" :hint="`of ${rows.length} in this period`" />
      <StatTile label="Money in" :value="dollars(sums.in)" hint="Transfers between accounts left out" />
      <StatTile label="Money out" :value="dollars(sums.out)" hint="Transfers between accounts left out" />
      <StatTile label="Needs review" :value="String(rows.filter((r) => r.review_status === 'needs_review').length)" to="/review" />
    </section>

    <div class="mb-3"><ViewChips :table="t" /></div>
    <DataTable :columns="t.columns.value" :rows="t.pageRows.value" :row-to="(r) => `/transactions?id=${r.id}`" @sort="t.setSort">
      <template #toolbar>
        <Toolbar v-model:q="t.q.value" search="Search description, merchant, category or note">
          <FilterChip :table="t" name="category" icon="tag" />
          <FilterChip :table="t" name="nature" icon="layers" />
          <FilterChip :table="t" name="flow" icon="filter" />
          <template #right><TableControls :table="t" export-name="transactions" /></template>
        </Toolbar>
      </template>
      <template #cell-date="{ row }">{{ day(row.date) }}</template>
      <template #cell-description="{ row }">
        <span class="font-medium text-ink">{{ row.merchant || row.description }}</span>
        <Badge v-if="row.review_status === 'needs_review'" tone="amber" dot class="ml-2">Review</Badge>
        <Badge v-if="row.items_count" tone="violet" class="ml-2">{{ row.items_count }} item{{ row.items_count === 1 ? '' : 's' }}</Badge>
        <Badge v-if="row.invoice_id" tone="green" class="ml-2">Receipt</Badge>
        <span v-if="row.merchant" class="block max-w-[420px] truncate text-xs text-ink-3">{{ row.description }}</span>
      </template>
      <template #cell-category="{ row }">
        <Badge :tone="categoryTone(row.category)" dot>{{ row.category }}</Badge>
        <span v-if="row.subcategory && row.subcategory !== row.merchant" class="block text-xs text-ink-3">{{ row.subcategory }}</span>
      </template>
      <template #cell-amount="{ row }"><span :class="['num font-semibold', row.amount > 0 ? 'text-emerald-700 dark:text-emerald-300' : 'text-ink']">{{ signed(row.amount) }}</span></template>
      <template #cell-balance="{ row }"><span class="num text-ink-3">{{ dollars(row.balance) }}</span></template>
      <template #empty>
        <EmptyState icon="search" :title="rows.length ? 'No transactions match' : 'No transactions in this period'" :text="rows.length ? 'Try another search, or clear the filters.' : 'Widen the period above, or import a bank statement.'">
          <template #actions><Btn v-if="rows.length" icon="x" @click="t.clearFilters(); t.setView('all')">Clear search and filters</Btn><Btn v-else icon="upload" to="/import">Import a statement</Btn></template>
        </EmptyState>
      </template>
      <template #footer><Pager :table="t" /></template>
    </DataTable>
  </DataFrame>

  <Overlay v-if="openId" side="right" @close="close">
    <TransactionDrawer :id="openId" @close="close" @changed="load.reload()" />
  </Overlay>
</template>
