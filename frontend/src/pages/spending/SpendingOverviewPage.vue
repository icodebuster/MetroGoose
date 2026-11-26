<script setup>
/** Coles spending overview: totals, spending per week or month, the biggest categories and products, and the latest invoices. */
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useSpending } from '@/stores/spending'
import { breakdown, productStats, spendByPeriod, sum, unitsOf } from '@/lib/spending/analytics'
import { dateMedium, matchOf, money, moneyCompact, moneyWhole, pct, timeOf } from '@/lib/spending/format'
import SpendingFrame from './_parts/SpendingFrame.vue'
import RankList from './_parts/RankList.vue'

const router = useRouter()
const { db, scope, filters, resetFilters } = useSpending()
const items = computed(() => scope.value.items)
const invoices = computed(() => scope.value.invoices)

const spent = computed(() => sum(items.value, (i) => i.net_amount))
const shops = computed(() => invoices.value.length)
const perShop = computed(() => (shops.value ? spent.value / shops.value : 0))
const dealSavings = computed(() => sum(items.value, (i) => i.discount_amount))
const printedSavings = computed(() => sum(invoices.value, (i) => i.total_savings || 0))
const flybuys = computed(() => sum(invoices.value, (i) => i.flybuys_redeemed))
const essentials = computed(() => sum(items.value.filter((i) => i.category.is_essential), (i) => i.net_amount))
const awaiting = computed(() => invoices.value.filter((i) => i.match_status === 'awaiting_statement'))

const granularity = ref('week')
const series = computed(() => spendByPeriod(items.value, granularity.value))
const chartRows = computed(() => series.value.map((p) => ({ period: p.detail, spent: p.value })))
const chartCols = [{ key: 'period', label: 'Period' }, { key: 'spent', label: 'Spent', align: 'right', format: money }]

const groupOf = (name) => db.value?.categories.find((c) => c.category_name === name)?.group_name || ''
const categories = computed(() =>
  breakdown(items.value, (i) => i.category.category_name).slice(0, 8).map((r) => ({ ...r, sublabel: `${pct(r.share)} of spending${r.label === 'Other' ? '' : ', ' + groupOf(r.key)}` })),
)
const topNames = computed(() =>
  productStats(items.value, 'name').sort((a, b) => b.spent - a.spent).slice(0, 8).map((r) => ({
    key: r.key,
    label: r.name,
    value: r.spent,
    sublabel: `Bought ${r.times} ${r.times === 1 ? 'time' : 'times'}${r.brands.length ? ': ' + r.brands.slice(0, 2).join(', ') : ''}`,
  })),
)
const latest = computed(() => [...invoices.value].reverse().slice(0, 5))
const unitsFor = (inv) => sum(db.value?.itemsByInvoice.get(inv.invoice_id) || [], unitsOf)

const openCategory = (row) => router.push({ name: 'spending-categories', query: { category: row.key } })
const openName = (row) => router.push({ name: 'spending-products', query: { name: row.label } })
</script>
<template>
  <SpendingFrame title="Coles spending" sub="What the household buys at Coles, from the receipts: item by item, with deals and Flybuys." :crumbs="['Coles spending', 'Overview']">
    <template #actions><Btn icon="upload" to="/import">Import receipts</Btn></template>

    <Card v-if="!items.length">
      <EmptyState icon="search" title="No spending matches these filters" text="Try a wider date range, or clear the filters.">
        <template #actions><Btn icon="x" @click="resetFilters">Clear filters</Btn></template>
      </EmptyState>
    </Card>

    <template v-else>
      <section aria-label="Summary" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatTile label="Spent" :value="money(spent)" :hint="`${shops} ${shops === 1 ? 'shop' : 'shops'}, about ${moneyWhole(perShop)} each`" />
        <StatTile label="Saved with deals" :value="money(dealSavings)" :hint="filters.group ? 'Multi-buy and offer discounts' : `Coles counted ${moneyWhole(printedSavings)} in total, including specials`" />
        <StatTile label="Paid with Flybuys" :value="money(flybuys)" :hint="flybuys ? 'Points used instead of money' : 'No points used in this period'" />
        <StatTile label="Essentials" :value="pct(spent ? essentials / spent : 0)" :hint="`${moneyWhole(spent - essentials)} went on treats and extras`" />
      </section>

      <Alert v-if="awaiting.length" tone="amber" icon="clock" class="mb-6" :title="`${awaiting.length} ${awaiting.length === 1 ? 'receipt is' : 'receipts are'} waiting for a bank statement`">
        {{ money(sum(awaiting, (i) => i.amount_paid)) }} is counted as provisional spending until the statement that covers those dates is imported.
        <template #actions><Btn size="sm" to="/import">Import a statement</Btn></template>
      </Alert>

      <ChartCard class="mb-6" title="Spending over time" :sub="granularity === 'week' ? 'Per week, starting Monday' : 'Per calendar month'" icon="bar-chart" :columns="chartCols" :rows="chartRows" export-name="coles-spending-over-time">
        <template #filters><Segmented v-model="granularity" :items="[{ key: 'week', label: 'Weekly' }, { key: 'month', label: 'Monthly' }]" size="sm" /></template>
        <ColumnChart :labels="series.map((p) => p.label)" :series="[{ label: 'Spent', data: series.map((p) => p.value) }]" :format="money" :tick-format="moneyCompact" :label="`Spending per ${granularity}`" />
      </ChartCard>

      <div class="mb-6 grid gap-4 lg:grid-cols-2">
        <Card title="Where the money goes" icon="pie">
          <template #actions><TextLink to="/spending/categories">All categories</TextLink></template>
          <SegmentBar class="mb-5" :data="[{ label: 'Essentials', value: essentials }, { label: 'Treats and extras', value: Math.max(0, spent - essentials), tone: 'amber' }]" :format="moneyWhole" />
          <RankList :rows="categories" :format="moneyWhole" @select="openCategory" />
        </Card>
        <Card title="What you buy most" sub="By everyday name, so all brands and sizes of an item count together." icon="package">
          <template #actions><TextLink to="/spending/products">All products</TextLink></template>
          <RankList :rows="topNames" :format="moneyWhole" tone="violet" @select="openName" />
        </Card>
      </div>

      <Card title="Latest invoices" icon="quote" flush bordered>
        <template #actions><TextLink to="/spending/invoices">All invoices</TextLink></template>
        <ItemList>
          <ListItem v-for="inv in latest" :key="inv.invoice_id" :to="`/spending/invoices/${inv.invoice_id}`" icon="quote"
            :title="`${dateMedium(inv.purchase_date)}, ${timeOf(inv.purchased_at)}`" :sub="`${inv.store.store_name}, ${unitsFor(inv)} items`">
            <template #right>
              <div class="flex items-center gap-3">
                <Badge :tone="matchOf(inv).tone" class="max-sm:hidden">{{ matchOf(inv).label }}</Badge>
                <div class="text-right">
                  <div class="num font-semibold text-ink">{{ money(inv.total_amount) }}</div>
                  <div v-if="inv.discount_amount" class="num text-[12.5px] text-emerald-700 dark:text-emerald-300">{{ money(inv.discount_amount) }} off</div>
                </div>
              </div>
            </template>
          </ListItem>
        </ItemList>
      </Card>
    </template>
  </SpendingFrame>
</template>
