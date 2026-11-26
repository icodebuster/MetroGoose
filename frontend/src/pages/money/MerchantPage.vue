<script setup>
/**
 * One merchant: everything paid to Coles, Amazon, Kmart and so on. A shop with receipts (Coles) also shows what was bought;
 * for the others, a payment can be broken down into items from its transaction.
 */
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { usePeriod } from '@/stores/period'
import { categoryTone } from '@/stores/meta'
import { day, dollars, dollars0, monthLabel } from '@/lib/money'
import { matchOf } from '@/lib/spending/format'
import DataFrame from '@/components/app/DataFrame.vue'
import EntryTable from './_parts/EntryTable.vue'

const route = useRoute()
const { params } = usePeriod()
const load = useLoad(() => api.get(`/merchants/${route.params.id}`, params.value), { watch: [params, () => route.params.id] })
const d = computed(() => load.data.value)
const s = computed(() => d.value?.summary || {})
const months = computed(() => d.value?.months || [])
const monthRows = computed(() => months.value.map((m) => ({ month: m, total: s.value.months?.[m] || 0 })))
const cols = [{ key: 'month', label: 'Month', format: (m) => monthLabel(m) }, { key: 'total', label: 'Spent', align: 'right', format: dollars }]
const split = computed(() => (d.value?.categories || []).map((c) => ({ label: c.category, value: c.total, tone: categoryTone(c.category) === 'brand' ? 'teal' : categoryTone(c.category) })))
const hasItems = computed(() => (d.value?.rows || []).some((r) => r.source === 'item'))
const labelCols = [{ key: 'subcategory', label: 'Label' }, { key: 'category', label: 'Category' }, { key: 'count', label: 'Lines', align: 'right' }, { key: 'total', label: 'Total', align: 'right' }]
const rc = computed(() => d.value?.receipts)
const groupData = computed(() => (rc.value?.groups || []).slice(0, 10).map((g) => ({ label: g.category, value: g.total, display: dollars0(g.total) })))
const invCols = [{ key: 'purchase_date', label: 'Date' }, { key: 'store', label: 'Store' }, { key: 'item_count', label: 'Items', align: 'right' },
  { key: 'amount_paid', label: 'Paid', align: 'right' }, { key: 'match_status', label: 'Bank' }]
</script>
<template>
  <DataFrame :title="d?.merchant.name || 'Merchant'" sub="Everything paid to this merchant, and what it was for."
    :crumbs="['Money', ['Expenses', '/expenses?tab=merchants'], d?.merchant.name || 'Merchant']" :load="load">
    <template #badges><Badge v-for="c in s.categories || []" :key="c" :tone="categoryTone(c)">{{ c }}</Badge></template>
    <template #actions><Btn icon="arrow-left" to="/expenses?tab=merchants">All merchants</Btn></template>

    <section aria-label="Totals for the period" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Spent" :value="dollars0(s.total)" />
      <StatTile label="Payments" :value="String(s.visits || 0)" :hint="s.first ? `First on ${day(s.first)}` : ''" />
      <StatTile label="Average payment" :value="dollars(s.avg_per_visit)" />
      <StatTile label="Last payment" :value="s.last ? day(s.last) : '-'" />
    </section>

    <div class="mb-6 grid gap-6 lg:grid-cols-2">
      <ChartCard title="By month" icon="bar-chart" :columns="cols" :rows="monthRows" :export-name="`merchant-${route.params.id}-by-month`">
        <ColumnChart :labels="months.map((m) => monthLabel(m, true))" :series="[{ label: d.merchant.name, data: monthRows.map((r) => r.total) }]" value-labels :format="dollars0" :label="`Spending at ${d.merchant.name} per month`" />
      </ChartCard>
      <Card title="What it was for" :sub="hasItems ? 'From the items you entered on each payment' : 'By category'" icon="pie">
        <SegmentBar v-if="split.length" :data="split" :format="dollars0" />
        <EmptyState v-else icon="pie" title="No spending in this period" small />
        <p v-if="!rc && split.length" class="mt-4 text-sm text-ink-3">
          Bought several things in one payment? Open the payment below and list them under "What was bought". Each item takes its own category, so the totals stay right.</p>
      </Card>
    </div>

    <Card v-if="!rc && d.subcategories.length > 1" title="Labels" sub="Items and labels recorded against this merchant" flush class="mb-6">
      <DataTable :columns="labelCols" :rows="d.subcategories" bare>
        <template #cell-category="{ row }"><Badge :tone="categoryTone(row.category)">{{ row.category }}</Badge></template>
        <template #cell-total="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.total) }}</span></template>
      </DataTable>
    </Card>

    <template v-if="rc">
      <div class="mb-6 grid gap-6 lg:grid-cols-2">
        <Card title="What was bought" :sub="`From ${rc.count} receipts, ${dollars0(rc.total)} at the till`" icon="package">
          <template #actions><Btn size="sm" to="/spending" icon-right="arrow-right">Coles spending</Btn></template>
          <HBarChart v-if="groupData.length" :data="groupData" :label-width="150" />
          <EmptyState v-else icon="package" title="No receipts in this period" small />
        </Card>
        <Card title="Receipts and bank" sub="Each receipt is bound to the bank payment that paid for it" icon="link">
          <KeyValueList>
            <KeyValue label="Receipts loaded">{{ rc.count }}</KeyValue>
            <KeyValue label="Linked to a bank payment">{{ rc.invoices.filter((i) => i.match_status === 'linked').length }}</KeyValue>
            <KeyValue label="Awaiting a statement">{{ rc.invoices.filter((i) => i.match_status === 'awaiting_statement').length }}</KeyValue>
            <KeyValue label="Not found in the bank">{{ rc.invoices.filter((i) => i.match_status === 'no_bank_match').length }}</KeyValue>
            <KeyValue label="Paid by card or cash">{{ dollars(rc.paid) }}</KeyValue>
          </KeyValueList>
          <p class="mt-3 text-sm text-ink-3">A linked receipt is never counted twice: the bank row carries the money and the receipt carries the detail.</p>
        </Card>
      </div>
      <Card title="Receipts" flush class="mb-6">
        <DataTable :columns="invCols" :rows="rc.invoices.slice(0, 12)" bare :row-to="(r) => `/spending/invoices/${r.id}`">
          <template #cell-purchase_date="{ row }">{{ day(row.purchase_date) }}</template>
          <template #cell-amount_paid="{ row }"><span class="num font-semibold text-ink">{{ dollars(row.amount_paid) }}</span></template>
          <template #cell-match_status="{ row }"><Badge :tone="matchOf(row).tone" dot>{{ matchOf(row).label }}</Badge></template>
        </DataTable>
        <template v-if="rc.invoices.length > 12" #footer><TextLink to="/spending/invoices">See all {{ rc.invoices.length }} receipts</TextLink></template>
      </Card>
    </template>

    <EntryTable :rows="d.rows" table-key="/merchant" :export-name="d.merchant.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')" :hide="['merchant']" title="Payments" />
  </DataFrame>
</template>
