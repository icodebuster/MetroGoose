<script setup>
/**
 * Two things that are not everyday living: savings brought in from elsewhere (and sent back out), and one-time
 * costs. Both follow the shared period and account filter. The first tab carries the household's own name for its savings category.
 */
import { computed, ref } from 'vue'
import { api } from '@/lib/api'
import { categoryName } from '@/stores/meta'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { usePeriod } from '@/stores/period'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, dollars, dollars0, signed } from '@/lib/money'

const { params } = usePeriod()
const load = useLoad(() => api.get('/planning/savings', params.value), { watch: params })
const s = computed(() => load.data.value?.savings)
const o = computed(() => load.data.value?.one_time)
const totals = computed(() => load.data.value?.totals || {})

const tab = ref('savings')
const tabs = computed(() => [
  { key: 'savings', label: categoryName('savings_in', 'Savings brought in'), icon: 'dollar', count: s.value?.transfers.length ?? 0 },
  { key: 'one-time', label: 'One-time costs', icon: 'home', count: o.value?.rows.length ?? 0 },
])

const transfers = useTable({
  key: '/savings/transfers',
  rows: () => s.value?.transfers || [],
  columns: [
    { key: 'date', label: 'Date', sort: true, nowrap: true },
    { key: 'person', label: 'Person', sort: true },
    { key: 'direction', label: 'Direction', sort: true, class: 'max-sm:hidden' },
    { key: 'account', label: 'Account', sort: true, class: 'max-md:hidden' },
    { key: 'description', label: 'Bank description', class: 'max-xl:hidden' },
    { key: 'amount', label: 'Amount', align: 'right', sort: true },
    { key: 'running_net', label: 'Running net', align: 'right', class: 'max-sm:hidden' },
  ],
  search: (r) => `${r.person} ${r.description} ${r.account} ${r.direction}`,
  views: [
    { key: 'all', label: 'All transfers', match: () => true },
    { key: 'in', label: 'Received', match: (r) => r.amount > 0 },
    { key: 'out', label: 'Sent back', match: (r) => r.amount < 0 },
  ],
  sort: { key: 'date', dir: 'desc' },
  pageSize: 25,
})

const oneTime = useTable({
  key: '/savings/one-time',
  rows: () => o.value?.rows || [],
  columns: [
    { key: 'date', label: 'Date', sort: true, nowrap: true },
    { key: 'merchant', label: 'Paid to', sort: true, class: 'sm:min-w-[150px]' },
    { key: 'category', label: 'Category', sort: true, class: 'max-sm:hidden' },
    { key: 'subcategory', label: 'What', sort: true, class: 'max-lg:hidden' },
    { key: 'account', label: 'Account', sort: true, class: 'max-md:hidden' },
    { key: 'amount', label: 'Amount', align: 'right', sort: true },
  ],
  search: (r) => `${r.merchant} ${r.description} ${r.category} ${r.subcategory} ${r.account}`,
  filters: {
    category: { label: 'Category', options: () => (o.value?.groups || []).map((g) => g.category), match: (r, v) => r.category === v },
  },
  sort: { key: 'amount', dir: 'desc' },
  pageSize: 25,
})
const rowTo = (r) => (r.txn_id ? `/transactions?id=${r.txn_id}` : undefined)
const groupBars = (g) => g.items.slice(0, 8).map((i) => ({ label: i.item, value: i.total, display: dollars0(i.total), tone: 'gray' }))
const livingShare = computed(() => (totals.value.expenses ? Math.round((o.value.total / totals.value.expenses) * 100) : 0))
</script>
<template>
  <DataFrame title="Savings and one-time costs" sub="Savings brought in from elsewhere, and costs that do not repeat." :crumbs="['Planning', 'Savings and one-time costs']" :load="load">
    <template v-if="s && o">
      <Tabs v-model:active="tab" :items="tabs" />

      <template v-if="tab === 'savings'">
        <Alert tone="violet" title="Savings are never counted as income" class="mb-6">
          Savings moved in from elsewhere are your own money arriving, so they are shown as money in but kept out of income, the run-rate and the projections.
        </Alert>
        <section aria-label="Savings totals" class="mb-6 grid grid-cols-1 gap-4 min-[440px]:grid-cols-2 lg:grid-cols-4">
          <StatTile label="Received" :value="dollars0(s.received)" :hint="`${s.transfers.filter((t) => t.amount > 0).length} transfers in`" icon="arrow-down" tone="violet" />
          <StatTile label="Sent back" :value="dollars0(s.sent)" :hint="`${s.transfers.filter((t) => t.amount < 0).length} transfers out`" icon="arrow-up" tone="amber" />
          <StatTile label="Net brought over" :value="dollars0(s.net)" hint="Received less sent back" icon="dollar" tone="green" />
          <StatTile label="Spent on one-time costs" :value="dollars0(o.total)" hint="In the same period" icon="home" tone="gray" />
        </section>

        <div v-if="s.people.length" class="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          <Card v-for="p in s.people" :key="p.person" :title="p.person" :sub="`${p.count} transfer${p.count === 1 ? '' : 's'}`" icon="user">
            <KeyValueList>
              <KeyValue label="Received">{{ dollars(p.received) }}</KeyValue>
              <KeyValue label="Sent back">{{ dollars(p.sent) }}</KeyValue>
              <KeyValue label="Net"><span class="font-semibold text-ink">{{ dollars(p.net) }}</span></KeyValue>
            </KeyValueList>
          </Card>
        </div>

        <div class="mb-3"><ViewChips :table="transfers" /></div>
        <DataTable :columns="transfers.columns.value" :rows="transfers.pageRows.value" :row-to="rowTo" @sort="transfers.setSort">
          <template #toolbar>
            <Toolbar v-model:q="transfers.q.value" search="Person or description">
              <template #right><TableControls :table="transfers" export-name="savings-transfers" /></template>
            </Toolbar>
          </template>
          <template #cell-date="{ row }"><span class="font-semibold text-ink">{{ day(row.date) }}</span></template>
          <template #cell-direction="{ row }"><Badge :tone="row.amount > 0 ? 'violet' : 'amber'">{{ row.direction }}</Badge></template>
          <template #cell-amount="{ row }"><span :class="['font-semibold', row.amount > 0 ? 'text-emerald-700 dark:text-emerald-300' : 'text-ink']">{{ signed(row.amount) }}</span></template>
          <template #cell-running_net="{ row }">{{ dollars0(row.running_net) }}</template>
          <template #empty><EmptyState icon="dollar" title="No savings transfers here" text="Nothing matches this period, account or search." small /></template>
          <template #footer><Pager :table="transfers" /></template>
        </DataTable>
        <p class="mt-3 text-xs text-ink-3">Running net adds up from the oldest transfer in the period.</p>
      </template>

      <template v-else>
        <Alert tone="blue" title="Kept out of averages" class="mb-6">
          One-time costs are real spending, but they do not repeat, so they are left out of the run-rate and the projections.
        </Alert>
        <section aria-label="One-time totals" class="mb-6 grid grid-cols-1 gap-4 min-[440px]:grid-cols-2 lg:grid-cols-4">
          <StatTile label="One-time costs" :value="dollars0(o.total)" :hint="`${o.rows.length} payment${o.rows.length === 1 ? '' : 's'}`" icon="home" tone="gray" />
          <StatTile v-for="g in o.groups.slice(0, 2)" :key="g.category" :label="g.category" :value="dollars0(g.total)" :hint="`${g.items.length} line${g.items.length === 1 ? '' : 's'}`"
            icon="tag" tone="blue" :to="`/expenses/categories/${g.category_id}`" />
          <StatTile label="Share of all spending" :value="`${livingShare}%`" :hint="`Of ${dollars0(totals.expenses)} spent in the period`" icon="pie" tone="amber" />
        </section>

        <div v-if="o.groups.length" class="mb-6 grid items-start gap-4 lg:grid-cols-2">
          <ChartCard v-for="g in o.groups" :key="g.category" :title="g.category" :sub="dollars(g.total)" icon="tag">
            <HBarChart :data="groupBars(g)" :label-width="140" :value-width="72" />
            <template v-if="g.items.length > 8" #footer>Showing the 8 largest of {{ g.items.length }} lines. The table below has every payment.</template>
          </ChartCard>
        </div>

        <DataTable :columns="oneTime.columns.value" :rows="oneTime.pageRows.value" :row-to="rowTo" @sort="oneTime.setSort">
          <template #toolbar>
            <Toolbar v-model:q="oneTime.q.value" search="Shop, item or category">
              <FilterChip :table="oneTime" name="category" icon="tag" />
              <template #right><TableControls :table="oneTime" export-name="one-time-costs" /></template>
            </Toolbar>
          </template>
          <template #cell-date="{ row }"><span class="font-semibold text-ink">{{ day(row.date) }}</span></template>
          <template #cell-merchant="{ row }">{{ row.merchant }}<span class="mt-0.5 block max-w-[320px] truncate text-xs text-ink-3 max-sm:hidden">{{ row.description }}</span></template>
          <template #cell-amount="{ row }"><span class="font-semibold text-ink">{{ dollars(row.amount) }}</span></template>
          <template #empty><EmptyState icon="home" title="No one-time costs here" text="Nothing matches this period, account or search." small /></template>
          <template #footer><Pager :table="oneTime" /></template>
        </DataTable>
      </template>
    </template>
  </DataFrame>
</template>
