<script setup>
/** One expense category: its months, the labels and merchants inside it, and every payment. */
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { usePeriod } from '@/stores/period'
import { dollars, dollars0, monthLabel, pct1 } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'
import RankList from '@/pages/spending/_parts/RankList.vue'
import EntryTable from './_parts/EntryTable.vue'

const route = useRoute()
const router = useRouter()
const { params } = usePeriod()
const load = useLoad(() => api.get(`/expenses/categories/${route.params.id}`, params.value), { watch: [params, () => route.params.id] })
const d = computed(() => load.data.value)
const s = computed(() => d.value?.summary || {})
const months = computed(() => d.value?.months || [])
const subs = computed(() => (s.value.subs || []).slice(0, 10).map((x) => ({ key: x.subcategory, label: x.subcategory, value: x.total, sublabel: `${x.count} payment${x.count === 1 ? '' : 's'}` })))
const merchants = computed(() => (s.value.merchants || []).slice(0, 10).map((x) => ({ key: x.merchant, id: x.merchant_id, label: x.merchant, value: x.total, sublabel: `${x.count} payment${x.count === 1 ? '' : 's'}` })))
const cols = [{ key: 'month', label: 'Month', format: (m) => monthLabel(m) }, { key: 'total', label: 'Spent', align: 'right', format: dollars }]
const monthRows = computed(() => months.value.map((m) => ({ month: m, total: s.value.months?.[m] || 0 })))
</script>
<template>
  <DataFrame :title="d?.category.name || 'Category'" :sub="d?.category.description || 'Every payment in this category.'"
    :crumbs="['Money', ['Expenses', '/expenses'], d?.category.name || 'Category']" :load="load">
    <template #actions><Btn icon="arrow-left" to="/expenses">All expenses</Btn></template>

    <section aria-label="Totals for the period" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Spent" :value="dollars0(s.total)" :hint="`${s.count} payment${s.count === 1 ? '' : 's'}`" />
      <StatTile label="Share of all spending" :value="pct1(s.share)" />
      <StatTile label="One-time" :value="dollars0(s.one_time)" hint="Kept out of averages" />
      <StatTile label="Awaiting statement" :value="dollars0(s.provisional)" hint="Receipts newer than the bank data" />
    </section>

    <ChartCard title="By month" icon="bar-chart" :columns="cols" :rows="monthRows" :export-name="`category-${route.params.id}-by-month`" class="mb-6">
      <ColumnChart :labels="months.map((m) => monthLabel(m, true))" :series="[{ label: d.category.name, data: monthRows.map((r) => r.total) }]" value-labels :format="dollars0" :label="`${d.category.name} spending per month`" />
    </ChartCard>

    <div class="mb-6 grid gap-6 lg:grid-cols-2">
      <Card title="Labels" sub="The finer split inside this category" icon="layers">
        <RankList v-if="subs.length" :rows="subs" :format="dollars0" @select="() => {}" />
        <EmptyState v-else icon="layers" title="Nothing in this period" small />
      </Card>
      <Card title="Merchants" sub="Open one to see only its payments" icon="tag">
        <RankList v-if="merchants.length" :rows="merchants" :format="dollars0" tone="violet" @select="(r) => r.id && router.push(`/merchants/${r.id}`)" />
        <EmptyState v-else icon="tag" title="Nothing in this period" small />
      </Card>
    </div>

    <EntryTable :rows="d.rows" :table-key="`/expenses/category`" :export-name="d.category.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')" :hide="['category']" title="Payments" />
  </DataFrame>
</template>
