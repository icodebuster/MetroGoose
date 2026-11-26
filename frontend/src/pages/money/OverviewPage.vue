<script setup>
/**
 * Overview: where the money came from and where it went in the chosen period, with what needs attention on top.
 * A household that is not set up yet sees a getting-started checklist first; it goes away once the required steps are done.
 */
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { usePeriod } from '@/stores/period'
import { day, dollars, dollars0, monthLabel } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'
import RankList from '@/pages/spending/_parts/RankList.vue'

const router = useRouter()
const { params } = usePeriod()
const load = useLoad(() => api.get('/overview', params.value), { watch: params })
const d = computed(() => load.data.value)
const t = computed(() => d.value?.totals || {})

// the hub and anything "kept" are not spending, so they are not coloured like a source
const flowNodes = computed(() => (d.value?.flow.nodes || []).map((n) => ({
  ...n, tone: n.kind === 'kept' ? 'green' : n.kind === 'hub' || n.label === 'From existing balance' ? 'gray' : undefined })))
const label = computed(() => Object.fromEntries((d.value?.flow.nodes || []).map((n) => [n.id, n.label])))
const flowRows = computed(() => (d.value?.flow.links || []).map((l) => ({ from: label.value[l.source], to: label.value[l.target], value: l.value })))
const flowCols = [{ key: 'from', label: 'From' }, { key: 'to', label: 'To' }, { key: 'value', label: 'Amount', align: 'right', format: dollars }]

const months = computed(() => d.value?.monthly || [])
const monthSeries = computed(() => [
  { label: 'Income', data: months.value.map((m) => m.income) },
  { label: 'Living costs', data: months.value.map((m) => m.living) },
  { label: 'One-time costs', data: months.value.map((m) => m.one_time) },
])
const monthCols = [{ key: 'month', label: 'Month', format: (m) => monthLabel(m) }, { key: 'income', label: 'Income', align: 'right', format: dollars },
  { key: 'savings_in', label: 'Savings in', align: 'right', format: dollars }, { key: 'living', label: 'Living costs', align: 'right', format: dollars },
  { key: 'one_time', label: 'One-time', align: 'right', format: dollars }, { key: 'savings_out', label: 'Savings out', align: 'right', format: dollars },
  { key: 'net', label: 'Kept', align: 'right', format: dollars }]

const categories = computed(() => (d.value?.categories || []).slice(0, 8).map((c) => ({ key: c.category_id, label: c.category, value: c.total,
  sublabel: `${c.share}% of spending, ${c.count} payment${c.count === 1 ? '' : 's'}${c.provisional ? `, ${dollars0(c.provisional)} awaiting statement` : ''}` })))
const merchants = computed(() => (d.value?.merchants || []).slice(0, 8).map((m) => ({ key: m.merchant_id ?? m.merchant, id: m.merchant_id, label: m.merchant, value: m.total,
  sublabel: `${m.visits} payment${m.visits === 1 ? '' : 's'} - ${m.categories.join(', ')}` })))
const balance = computed(() => (d.value?.accounts || []).reduce((a, x) => a + x.balance, 0))
const alerts = computed(() => d.value?.alerts || {})
const reviewCount = computed(() => (alerts.value.needs_review || 0) + (alerts.value.products_to_review || 0))

// What the install has so far. It is asked again whenever the overview reloads, so finishing a step elsewhere ticks it here.
const setup = useLoad(() => api.get('/settings/setup'), { watch: d })
const steps = computed(() => {
  const s = setup.data.value
  if (!s) return []
  return [
    { id: 'members', title: 'Add the people in the household', desc: 'Each person can own bank accounts and be linked to a sign-in.', done: s.members > 0, to: '/settings/household', action: 'Open Household' },
    { id: 'accounts', title: 'Add your bank accounts', desc: 'A statement is matched to its account by the last 4 digits of the account number, so add each account before importing.', done: s.accounts > 0, to: '/settings/household', action: 'Open Household' },
    { id: 'statements', title: 'Import a bank statement', desc: 'Download the transaction listing PDF from NetBank or the CommBank app, then drop it in.', done: s.statements > 0, to: '/import', action: 'Open Import' },
    { id: 'income', title: 'Add regular income', desc: 'Pay that arrives on a schedule, so the run-rate and the projection know what comes in.', done: s.income_sources > 0, to: '/bills', action: 'Open Bills and projections' },
    { id: 'bills', title: 'Add rent and regular bills', desc: 'They are the fixed costs in the run-rate, and they drive what is due and what looks missed.', done: s.bills > 0, to: '/bills', action: 'Open Bills and projections' },
    { id: 'averages', title: 'Choose where averages start', desc: 'Until you do, weekly averages run over everything loaded. Pick the day everyday life settled.', done: s.averages_set, to: '/settings/household', action: 'Open Household', optional: true },
    { id: 'receipts', title: 'Import a Coles receipt', desc: 'Receipts add what was bought, item by item, and link to the bank payment that paid for them.', done: s.receipts > 0, to: '/import', action: 'Open Import', optional: true },
    { id: 'ai', title: 'Switch on AI categorisation', desc: 'New merchants and products are then suggested automatically. Set ANTHROPIC_API_KEY in the .env file and restart the API.', done: s.ai, to: '/settings/household', action: 'See how', optional: true },
  ]
})
const settingUp = computed(() => steps.value.some((i) => !i.optional && !i.done))
</script>
<template>
  <DataFrame title="Overview" sub="Where the money comes from and where it goes." :crumbs="['Money', 'Overview']" :load="load">
    <template #actions><Btn variant="primary" icon="upload" to="/import">Import PDFs</Btn></template>
    <template v-if="settingUp" #above>
      <OnboardingChecklist :items="steps" title="Set up your household" collapsible class="mb-6" />
    </template>

    <div v-if="reviewCount || alerts.missed_bills?.length || alerts.awaiting_statement?.count" class="mb-6 flex flex-col gap-3">
      <Alert v-if="reviewCount" tone="amber" :title="`${reviewCount} item${reviewCount === 1 ? '' : 's'} to review`">
        New merchants or products were categorised automatically. Check them once and they are remembered.
        <template #actions><Btn size="sm" to="/review" icon-right="arrow-right">Open review</Btn></template>
      </Alert>
      <Alert v-if="alerts.missed_bills?.length" tone="red" :title="`${alerts.missed_bills.length} bill${alerts.missed_bills.length === 1 ? '' : 's'} may have been missed`">
        <ul class="list-disc pl-5"><li v-for="m in alerts.missed_bills" :key="m.item + m.expected">{{ m.item }} ({{ dollars(m.amount) }}), expected around {{ day(m.expected) }}.</li></ul>
        <template #actions><Btn size="sm" to="/bills" icon-right="arrow-right">Bills</Btn></template>
      </Alert>
      <Alert v-if="alerts.awaiting_statement?.count" tone="blue" :title="alerts.awaiting_statement.count === 1 ? '1 receipt is waiting for a bank statement' : `${alerts.awaiting_statement.count} receipts are waiting for a bank statement`">
        {{ dollars(alerts.awaiting_statement.amount) }} of receipts are newer than the statements loaded. They count as spending now and
        link to their bank rows when the statement is uploaded, so nothing is counted twice.
        <template #actions><Btn size="sm" to="/import" icon="upload">Upload statement</Btn></template>
      </Alert>
    </div>

    <section aria-label="Totals for the period" class="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile label="Money in" :value="dollars0(t.money_in)" :hint="`${dollars0(t.income)} earned, ${dollars0(t.savings_in)} savings`" icon="arrow-down-right" tone="green" to="/income" />
      <StatTile label="Money out" :value="dollars0(t.money_out)" :hint="`${dollars0(t.living)} living, ${dollars0(t.one_time)} one-time`" icon="arrow-up-right" tone="amber" to="/expenses" />
      <StatTile label="Income less living costs" :value="dollars0(t.income_minus_living)" hint="Savings and one-time costs left out" icon="gauge" :tone="t.income_minus_living >= 0 ? 'green' : 'red'" to="/run-rate" />
      <StatTile label="In the bank now" :value="dollars0(balance)" :hint="(d.accounts || []).map((a) => `${a.member} ${dollars0(a.balance)}`).join(', ')" icon="building" tone="blue" to="/accounts" />
    </section>

    <ChartCard title="Money flow" sub="Sources on the left, the household accounts in the middle, where it went on the right" icon="route" :columns="flowCols" :rows="flowRows" export-name="money-flow" class="mb-6">
      <SankeyChart :nodes="flowNodes" :links="d.flow.links" :format="dollars0" :height="420" label="Money flow from sources to spending categories" empty-text="No money moved in this period" />
      <template #footer>Ribbons are as thick as the amount. Transfers between your own accounts are left out. Hover or tab to a group to read its flows.</template>
    </ChartCard>

    <div class="mb-6 grid gap-6 lg:grid-cols-2">
      <Card title="Where it went" sub="Spending by category" icon="pie">
        <template #actions><Btn size="sm" to="/expenses" icon-right="arrow-right">All expenses</Btn></template>
        <RankList v-if="categories.length" :rows="categories" :format="dollars0" @select="(r) => router.push(`/expenses/categories/${r.key}`)" />
        <EmptyState v-else icon="pie" title="No spending in this period" small />
      </Card>
      <Card title="Who it went to" sub="Top merchants" icon="tag">
        <template #actions><Btn size="sm" to="/expenses?tab=merchants" icon-right="arrow-right">All merchants</Btn></template>
        <RankList v-if="merchants.length" :rows="merchants" :format="dollars0" tone="violet" @select="(r) => r.id && router.push(`/merchants/${r.id}`)" />
        <EmptyState v-else icon="tag" title="No merchants in this period" small />
      </Card>
    </div>

    <ChartCard title="Month by month" sub="Income against living and one-time costs" icon="bar-chart" :columns="monthCols" :rows="months" export-name="month-by-month">
      <ColumnChart :labels="months.map((m) => monthLabel(m.month, true))" :series="monthSeries" :format="dollars0" label="Income, living costs and one-time costs per month" />
      <template #footer>Savings brought in are money in but not income, so they are not in this chart. Switch to the table to see them.</template>
    </ChartCard>
  </DataFrame>
</template>
