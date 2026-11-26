<script setup>
/** Expenses: where the money went, by category or by merchant. Open either to see the payments behind it. */
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { usePeriod } from '@/stores/period'
import { categoryTone } from '@/stores/meta'
import { day, dollars, dollars0, monthLabel, pct1 } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'

const route = useRoute()
const router = useRouter()
const { params } = usePeriod()
const load = useLoad(() => api.get('/expenses', params.value), { watch: params })
const merch = useLoad(() => api.get('/merchants', params.value), { watch: params })
const d = computed(() => load.data.value)
const t = computed(() => d.value?.totals || {})

const tab = ref(route.query.tab === 'merchants' ? 'merchants' : 'categories')
watch(tab, (v) => router.replace({ query: v === 'merchants' ? { tab: 'merchants' } : {} }))
const tabs = computed(() => [{ key: 'categories', label: 'By category', count: d.value?.categories.length }, { key: 'merchants', label: 'By merchant', count: merch.data.value?.merchants.length }])

// the five biggest categories get their own colour; the rest fold into "Other" so the chart stays readable
const months = computed(() => d.value?.months || [])
const series = computed(() => {
  const cats = d.value?.categories || []
  const top = cats.slice(0, 5).map((c) => ({ label: c.category, data: months.value.map((m) => c.months[m] || 0) }))
  const rest = cats.slice(5)
  if (rest.length) top.push({ label: 'Other', tone: 'gray', data: months.value.map((m) => Math.round(rest.reduce((a, c) => a + (c.months[m] || 0), 0) * 100) / 100) })
  return top
})
const chartCols = computed(() => [{ key: 'category', label: 'Category' }, ...months.value.map((m) => ({ key: m, label: monthLabel(m, true), align: 'right', format: dollars })),
  { key: 'total', label: 'Total', align: 'right', format: dollars }])
const chartRows = computed(() => (d.value?.categories || []).map((c) => ({ category: c.category, ...c.months, total: c.total })))

const ct = useTable({
  key: '/expenses/categories',
  rows: () => d.value?.categories || [],
  columns: [
    { key: 'category', label: 'Category', sort: true },
    { key: 'count', label: 'Payments', align: 'right', sort: true },
    { key: 'share', label: 'Share', sort: true, width: '180px' },
    { key: 'one_time', label: 'One-time', align: 'right', sort: true },
    { key: 'total', label: 'Total', align: 'right', sort: true },
  ],
  search: (r) => `${r.category} ${r.subs.map((s) => s.subcategory).join(' ')} ${r.merchants.map((m) => m.merchant).join(' ')}`,
  sort: { key: 'total', dir: 'desc' },
  pageSize: 50,
})
const mt = useTable({
  key: '/expenses/merchants',
  rows: () => merch.data.value?.merchants || [],
  columns: [
    { key: 'merchant', label: 'Merchant', sort: true },
    { key: 'categories', label: 'Category', sort: (r) => r.categories.join(', ') },
    { key: 'visits', label: 'Payments', align: 'right', sort: true },
    { key: 'avg_per_visit', label: 'Average', align: 'right', sort: true },
    { key: 'last', label: 'Last', sort: true, nowrap: true },
    { key: 'total', label: 'Total', align: 'right', sort: true },
  ],
  search: (r) => `${r.merchant} ${r.categories.join(' ')}`,
  sort: { key: 'total', dir: 'desc' },
  pageSize: 25,
})
const open = ref([])
</script>
<template>
  <DataFrame title="Expenses" sub="Where the money went. Pick a category or a merchant, such as Coles or Amazon, to see every payment." :crumbs="['Money', 'Expenses']" :load="load">
    <section aria-label="Totals for the period" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Total spent" :value="dollars0(t.expenses)" :hint="`${d.categories.length} categories`" />
      <StatTile label="Living costs" :value="dollars0(t.living)" hint="Rent, household, bills, shopping" to="/run-rate" />
      <StatTile label="One-time costs" :value="dollars0(t.one_time)" hint="Kept out of averages" to="/savings" />
      <StatTile label="Awaiting statement" :value="dollars0(t.provisional)" hint="Receipts newer than the bank data" to="/review" />
    </section>

    <ChartCard title="Spending by month" sub="The five largest categories, with the rest grouped" icon="bar-chart" :columns="chartCols" :rows="chartRows" export-name="spending-by-month" class="mb-6">
      <ColumnChart :labels="months.map((m) => monthLabel(m, true))" :series="series" stacked :format="dollars0" label="Spending per month by category" />
    </ChartCard>

    <Tabs :items="tabs" v-model:active="tab" />

    <DataTable v-if="tab === 'categories'" :columns="ct.columns.value" :rows="ct.pageRows.value" :row-to="(r) => `/expenses/categories/${r.category_id}`"
      expandable v-model:expanded="open" @sort="ct.setSort">
      <template #toolbar>
        <Toolbar v-model:q="ct.q.value" search="Search category, label or merchant"><template #right><TableControls :table="ct" export-name="expenses-by-category" /></template></Toolbar>
      </template>
      <template #cell-category="{ row }">
        <Badge :tone="categoryTone(row.category)" dot>{{ row.category }}</Badge>
        <span v-if="row.provisional" class="ml-2 text-xs text-ink-3">{{ dollars0(row.provisional) }} awaiting statement</span>
      </template>
      <template #cell-share="{ row }"><Meter :value="row.share" :max="100" width="96px" :format="pct1" /><span class="num ml-2 text-xs text-ink-3">{{ pct1(row.share) }}</span></template>
      <template #cell-one_time="{ row }"><span v-if="row.one_time" class="num">{{ dollars(row.one_time) }}</span></template>
      <template #cell-total="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.total) }}</span></template>
      <template #expand="{ row }">
        <div class="grid gap-6 px-2 py-2 md:grid-cols-2">
          <div>
            <div class="eyebrow mb-2">Labels in {{ row.category }}</div>
            <ul class="divide-y divide-line text-sm">
              <li v-for="s in row.subs.slice(0, 8)" :key="s.subcategory" class="flex justify-between gap-3 py-1.5"><span class="min-w-0 truncate text-ink-2">{{ s.subcategory }}</span>
                <span class="num shrink-0 text-ink">{{ dollars(s.total) }}<span class="ml-2 text-xs text-ink-3">{{ s.count }}</span></span></li>
            </ul>
          </div>
          <div>
            <div class="eyebrow mb-2">Merchants</div>
            <ul class="divide-y divide-line text-sm">
              <li v-for="m in row.merchants.slice(0, 8)" :key="m.merchant" class="flex justify-between gap-3 py-1.5">
                <TextLink v-if="m.merchant_id" :to="`/merchants/${m.merchant_id}`">{{ m.merchant }}</TextLink><span v-else class="text-ink-2">{{ m.merchant }}</span>
                <span class="num shrink-0 text-ink">{{ dollars(m.total) }}<span class="ml-2 text-xs text-ink-3">{{ m.count }}</span></span></li>
            </ul>
          </div>
        </div>
      </template>
      <template #empty><EmptyState icon="pie" title="No spending found" text="Try another search or a wider period." small /></template>
    </DataTable>

    <DataTable v-else :columns="mt.columns.value" :rows="mt.pageRows.value" :row-to="(r) => (r.merchant_id ? `/merchants/${r.merchant_id}` : null)" @sort="mt.setSort">
      <template #toolbar>
        <Toolbar v-model:q="mt.q.value" search="Search merchant, like Coles or Amazon"><template #right><TableControls :table="mt" export-name="expenses-by-merchant" /></template></Toolbar>
      </template>
      <template #cell-merchant="{ row }"><span class="font-semibold text-ink">{{ row.merchant }}</span></template>
      <template #cell-categories="{ row }"><span class="flex flex-wrap gap-1"><Badge v-for="c in row.categories" :key="c" :tone="categoryTone(c)">{{ c }}</Badge></span></template>
      <template #cell-avg_per_visit="{ row }"><span class="num">{{ dollars(row.avg_per_visit) }}</span></template>
      <template #cell-last="{ row }">{{ day(row.last) }}</template>
      <template #cell-total="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.total) }}</span></template>
      <template #empty><EmptyState icon="tag" title="No merchants found" text="Try another search or a wider period." small /></template>
      <template #footer><Pager :table="mt" /></template>
    </DataTable>
  </DataFrame>
</template>
