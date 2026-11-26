<script setup>
/** Income: every dollar that came in, by source and month. Earned income and savings brought over are kept apart. */
import { computed } from 'vue'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { usePeriod } from '@/stores/period'
import { categoryByKey, categoryName } from '@/stores/meta'
import { day, dollars, dollars0, monthLabel, FLOW_LABEL, FLOW_TONE } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'
import EntryTable from './_parts/EntryTable.vue'

const { params } = usePeriod()
const load = useLoad(() => api.get('/income', params.value), { watch: params })
const d = computed(() => load.data.value)
const t = computed(() => d.value?.totals || {})
const months = computed(() => d.value?.monthly || [])
// the household's own names for the built-in salary and savings categories
const salaryName = computed(() => categoryName('salary', 'Salary'))
const savingsName = computed(() => categoryName('savings_in', 'Savings brought in'))
const series = computed(() => [
  { label: salaryName.value, data: months.value.map((m) => m.salary) },
  { label: savingsName.value, data: months.value.map((m) => m.savings_in) },
  { label: 'Refunds and other', data: months.value.map((m) => Math.round((m.income - m.salary) * 100) / 100), tone: 'gray' },
])
const cols = computed(() => [{ key: 'month', label: 'Month', format: (m) => monthLabel(m) }, { key: 'salary', label: salaryName.value, align: 'right', format: dollars },
  { key: 'other', label: 'Refunds and other', align: 'right', format: dollars }, { key: 'savings_in', label: savingsName.value, align: 'right', format: dollars },
  { key: 'money_in', label: 'Total in', align: 'right', format: dollars }])
const rows = computed(() => months.value.map((m) => ({ ...m, other: Math.round((m.income - m.salary) * 100) / 100 })))
const sources = computed(() => d.value?.sources || [])
const sourceCols = [{ key: 'source', label: 'Source' }, { key: 'category', label: 'Type' }, { key: 'count', label: 'Payments', align: 'right' },
  { key: 'last', label: 'Last received' }, { key: 'total', label: 'Total', align: 'right' }]
const pays = computed(() => sources.value.find((s) => s.category_id === categoryByKey('salary')?.id))
</script>
<template>
  <DataFrame title="Income" sub="Money in by source: pay, refunds, and savings brought in." :crumbs="['Money', 'Income']" :load="load">
    <section aria-label="Totals for the period" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Total money in" :value="dollars0(t.money_in)" hint="Income plus savings" />
      <StatTile :label="salaryName" :value="dollars0(t.salary)" :hint="pays ? `${pays.count} pays from ${pays.source}` : 'No pay in this period'" />
      <StatTile :label="savingsName" :value="dollars0(t.savings_in)" hint="Your own money, never counted as income" to="/savings" />
      <StatTile label="Refunds and other" :value="dollars(Math.round((t.income - t.salary) * 100) / 100)" hint="Money back from shops" />
    </section>

    <ChartCard title="Money in by month" icon="bar-chart" :columns="cols" :rows="rows" export-name="money-in-by-month" class="mb-6">
      <ColumnChart :labels="months.map((m) => monthLabel(m.month, true))" :series="series" stacked :format="dollars0" label="Money in per month by source" />
      <template #footer>A new employer shows up here as its own source after the first pay.</template>
    </ChartCard>

    <Card title="Sources" sub="Who the money came from" flush class="mb-6">
      <DataTable :columns="sourceCols" :rows="sources" bare :row-to="(r) => (r.merchant_id ? `/merchants/${r.merchant_id}` : null)">
        <template #cell-source="{ row }"><span class="font-semibold text-ink">{{ row.source }}</span></template>
        <template #cell-category="{ row }"><Badge :tone="FLOW_TONE[row.flow]">{{ row.category }}</Badge><span class="ml-2 text-xs text-ink-3">{{ FLOW_LABEL[row.flow] }}</span></template>
        <template #cell-last="{ row }">{{ day(row.last) }}</template>
        <template #cell-total="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.total) }}</span></template>
        <template #empty><EmptyState icon="trending" title="No money came in during this period" small /></template>
      </DataTable>
    </Card>

    <EntryTable :rows="d.rows" table-key="/income" export-name="income" title="Every payment in" />
  </DataFrame>
</template>
