<script setup>
/**
 * Bills and projections: what looks missed, what is due next, where the balance is heading, and the schedule
 * (bills and regular income) all of that is worked out from.
 */
import { computed, ref } from 'vue'
import { api } from '@/lib/api'
import { confirm, toast } from '@/lib/ui'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { meta } from '@/stores/meta'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, dayShort, dollars, dollars0, monthLabel, monthLong, signed } from '@/lib/money'
import BillForm from './_parts/BillForm.vue'
import IncomeForm from './_parts/IncomeForm.vue'

const load = useLoad(async () => {
  const [bills, income, household] = await Promise.all([api.get('/planning/bills'), api.get('/planning/income-sources'), api.get('/settings/household')])
  return { ...bills, income, members: household.members }
})
const d = computed(() => load.data.value)
const merchantNames = computed(() => meta.merchants.map((m) => m.name))

/* ---- headline numbers ---- */
const daysUntil = (iso) => Math.round((new Date(iso + 'T00:00:00') - new Date(d.value.as_of + 'T00:00:00')) / 86400000)
const next = computed(() => d.value?.upcoming[0] || null)
const next30 = computed(() => (d.value?.upcoming || []).filter((u) => daysUntil(u.due) <= 30))
const next30Total = computed(() => next30.value.reduce((s, u) => s + u.amount, 0))
const lastProjection = computed(() => d.value?.projections[d.value.projections.length - 1] || null)

/* ---- projection ---- */
const projLabels = computed(() => [dayShort(d.value.as_of), ...d.value.projections.map((p) => monthLabel(p.month, true))])
const projSeries = computed(() => [{ label: 'Projected balance', data: [d.value.balance, ...d.value.projections.map((p) => p.projected_balance)] }])
const projCols = [
  { key: 'month', label: 'Month' },
  { key: 'paydays', label: 'Paydays', align: 'right', class: 'max-lg:hidden' },
  { key: 'income', label: 'Income', align: 'right', class: 'max-sm:hidden' },
  { key: 'rent', label: 'Rent', align: 'right', class: 'max-md:hidden' },
  { key: 'bills', label: 'Bills', align: 'right', class: 'max-md:hidden' },
  { key: 'variable', label: 'Variable', align: 'right', class: 'max-md:hidden' },
  { key: 'total_expenses', label: 'Costs', align: 'right', class: 'max-sm:hidden md:hidden' },
  { key: 'net', label: 'Net', align: 'right' },
  { key: 'projected_balance', label: 'Balance', align: 'right' },
]
const projRows = computed(() => d.value.projections.map((p) => ({ ...p, id: p.month })))

/* ---- upcoming ---- */
const upcoming = useTable({
  key: '/bills/upcoming',
  rows: () => (d.value?.upcoming || []).map((u, i) => ({ ...u, id: `${u.due}-${u.bill_id}-${i}` })),
  columns: [
    { key: 'due', label: 'Due', sort: true, nowrap: true },
    { key: 'item', label: 'Bill', sort: true, class: 'sm:min-w-[160px]' },
    { key: 'who', label: 'Paid by', sort: true, class: 'max-sm:hidden' },
    { key: 'note', label: 'Schedule', class: 'max-lg:hidden' },
    { key: 'amount', label: 'Amount', align: 'right', sort: true },
  ],
  search: (r) => `${r.item} ${r.who} ${r.note}`,
  views: [
    { key: 'all', label: 'All upcoming', match: () => true },
    { key: '30', label: 'Next 30 days', match: (r) => daysUntil(r.due) <= 30 },
    { key: 'rent', label: 'Rent', match: (r) => /every \d+ days/i.test(r.note) },
    { key: 'est', label: 'Estimated', match: (r) => r.estimated },
  ],
  sort: { key: 'due', dir: 'asc' },
  pageSize: 10,
})

/* ---- schedule ---- */
const CADENCE = { monthly: 'Monthly', quarterly: 'Quarterly', every_n_days: 'Every N days' }
const when = (b) => (b.cadence === 'monthly' ? `Day ${b.day_of_month} of each month` : b.cadence === 'quarterly' ? `Quarterly, next ${day(b.anchor_date)}` : `Every ${b.every_days} days from ${day(b.anchor_date)}`)
const billCols = [
  { key: 'name', label: 'Bill', class: 'sm:min-w-[170px]' },
  { key: 'when', label: 'Schedule', class: 'max-sm:hidden' },
  { key: 'amount', label: 'Amount', align: 'right' },
  { key: 'actions', label: '', align: 'right', nowrap: true },
]
const billRows = computed(() => (d.value?.bills || []).map((b) => ({ ...b, when: when(b), _muted: !b.is_active })))
const incomeCols = [
  { key: 'name', label: 'Income' },
  { key: 'amount', label: 'Each pay', align: 'right' },
  { key: 'actions', label: '', align: 'right', nowrap: true },
]
const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const incomeRows = computed(() => (d.value?.income || []).map((i) => ({ ...i,
  when: i.cadence === 'weekly' ? `Weekly on ${WEEKDAYS[i.weekday ?? 0]}` : i.cadence === 'fortnightly' ? 'Fortnightly' : 'Monthly', _muted: !i.is_active })))

const billForm = ref(null) // { bill } while the modal is open
const incomeForm = ref(null)
function saved() { billForm.value = null; incomeForm.value = null; load.reload() }

async function removeBill(b) {
  if (!(await confirm({ title: `Delete ${b.name}?`, body: 'It leaves the run-rate, the upcoming list and the projection. Past transactions are not touched.', confirmLabel: 'Delete bill', danger: true }))) return
  try { await api.del(`/planning/bills/${b.id}`); toast('Bill deleted'); load.reload() } catch (e) { toast(e.message, 'error') }
}
async function removeIncome(i) {
  if (!(await confirm({ title: `Delete ${i.name}?`, body: 'Projections will no longer count this pay. Past transactions are not touched.', confirmLabel: 'Delete income', danger: true }))) return
  try { await api.del(`/planning/income-sources/${i.id}`); toast('Income deleted'); load.reload() } catch (e) { toast(e.message, 'error') }
}
const signClass = (n) => ((n || 0) < 0 ? 'text-red-700 dark:text-red-300' : 'text-emerald-700 dark:text-emerald-300')
</script>
<template>
  <DataFrame title="Bills and projections" sub="What is due, what looks missed, and where the balance is heading." :crumbs="['Planning', 'Bills and projections']" :load="load" period="none">
    <template #actions>
      <Btn variant="primary" icon="plus" @click="billForm = { bill: null }">Add bill</Btn>
    </template>
    <template v-if="d">
      <section aria-label="Summary" class="mb-6 grid grid-cols-1 gap-4 min-[440px]:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Balance now" :value="dollars0(d.balance)" :hint="`All accounts, as at ${day(d.as_of)}`" icon="dollar" tone="green" />
        <StatTile label="Next bill" :value="next ? dollars(next.amount) : '-'" :hint="next ? `${next.item}, ${day(next.due)}` : 'Nothing scheduled'" icon="calendar-check" tone="blue" />
        <StatTile label="Due in the next 30 days" :value="dollars0(next30Total)" :hint="`${next30.length} payment${next30.length === 1 ? '' : 's'}`" icon="calendar-range" tone="amber" />
        <StatTile :label="lastProjection ? `Projected for ${monthLong(lastProjection.month)}` : 'Projected balance'" :value="lastProjection ? dollars0(lastProjection.projected_balance) : '-'"
          :hint="lastProjection ? `${signed(lastProjection.projected_balance - d.balance)} from now` : ''" icon="trending" :tone="lastProjection && lastProjection.projected_balance < d.balance ? 'red' : 'green'" />
      </section>

      <Alert v-if="d.missed.length" tone="amber" :title="`${d.missed.length} payment${d.missed.length === 1 ? '' : 's'} may have been missed`" class="mb-6">
        <ul class="mt-1 flex flex-col gap-1">
          <li v-for="m in d.missed" :key="`${m.bill_id}-${m.expected}`">
            <span class="font-semibold">{{ m.item }}</span>, {{ dollars(m.amount) }}, expected around {{ day(m.expected) }}. {{ m.note }}.
          </li>
        </ul>
        <p class="mt-2">This list only knows what is in the statements loaded so far. A payment made after the last statement shows here until the next one is imported.</p>
        <Btn size="sm" icon="upload" to="/import" class="mt-3">Import a statement</Btn>
      </Alert>
      <Alert v-else tone="green" title="No missed payments found" class="mb-6">Every scheduled bill has a payment near its usual date in the statements loaded so far.</Alert>

      <div class="mb-6 flex flex-col gap-4">
        <ChartCard title="Projected balance" :sub="`From ${dollars0(d.balance)} on ${day(d.as_of)}`" icon="trending">
          <LineChart :labels="projLabels" :series="projSeries" :format="dollars0" :from-zero="false" :height="220" area end-labels label="Projected balance at the end of each month" />
          <template #footer>Regular pay in, scheduled bills and average variable spending out. One-time costs and savings transfers are not projected.</template>
        </ChartCard>
        <DataTable :columns="projCols" :rows="projRows">
          <template #cell-month="{ row }"><span class="font-semibold text-ink">{{ monthLabel(row.month) }}</span></template>
          <template #cell-income="{ row }">{{ dollars0(row.income) }}</template>
          <template #cell-rent="{ row }">{{ dollars0(row.rent) }}<span class="block text-xs text-ink-3">{{ row.rent_payments }} payment{{ row.rent_payments === 1 ? '' : 's' }}</span></template>
          <template #cell-bills="{ row }">{{ dollars0(row.bills) }}</template>
          <template #cell-variable="{ row }">{{ dollars0(row.variable) }}</template>
          <template #cell-total_expenses="{ row }">{{ dollars0(row.total_expenses) }}</template>
          <template #cell-net="{ row }"><span :class="['font-semibold', signClass(row.net)]">{{ signed(row.net) }}</span></template>
          <template #cell-projected_balance="{ row }"><span class="font-semibold text-ink">{{ dollars0(row.projected_balance) }}</span><span class="block text-xs text-ink-3">at month end</span></template>
          <template #empty><EmptyState icon="trending" title="No projection yet" text="Add regular income and bills below to project the balance." small /></template>
        </DataTable>
      </div>

      <SectionTitle title="Upcoming bills" :count="upcoming.total.value" />
      <div class="mb-3"><ViewChips :table="upcoming" /></div>
      <DataTable :columns="upcoming.columns.value" :rows="upcoming.pageRows.value" class="mb-6" @sort="upcoming.setSort">
        <template #toolbar>
          <Toolbar v-model:q="upcoming.q.value" search="Search bills">
            <template #right><TableControls :table="upcoming" export-name="upcoming-bills" /></template>
          </Toolbar>
        </template>
        <template #cell-due="{ row }">
          <span class="font-semibold text-ink">{{ day(row.due) }}</span>
          <span class="text-xs text-ink-3 max-sm:block sm:ml-2">in {{ daysUntil(row.due) }} day{{ daysUntil(row.due) === 1 ? '' : 's' }}</span>
        </template>
        <template #cell-item="{ row }">{{ row.item }}<Badge v-if="row.estimated" tone="amber" class="ml-2">Estimated</Badge></template>
        <template #cell-amount="{ row }"><span class="font-semibold text-ink">{{ dollars(row.amount) }}</span></template>
        <template #empty><EmptyState icon="calendar-check" title="No bills match" text="Clear the search, or add a bill to the schedule." small /></template>
        <template #footer><Pager :table="upcoming" /></template>
      </DataTable>

      <div class="grid items-start gap-4 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Card title="Bill schedule" sub="Rent and bills expected on a schedule." icon="calendar-check" flush>
          <template #actions><Btn size="sm" icon="plus" @click="billForm = { bill: null }">Add bill</Btn></template>
          <DataTable :columns="billCols" :rows="billRows" bare>
            <template #cell-name="{ row }">
              <span class="font-medium text-ink">{{ row.name }}</span>
              <Badge v-if="row.kind === 'rent'" tone="blue" class="ml-2">Rent</Badge>
              <Badge v-if="!row.is_active" tone="gray" class="ml-2">Paused</Badge>
              <span class="mt-0.5 block text-xs text-ink-3">{{ row.who ? `Paid by ${row.who}` : 'No payer set' }} · {{ row.merchant || 'no merchant' }}<span class="sm:hidden"> · {{ row.when }}</span></span>
            </template>
            <template #cell-when="{ row }">{{ row.when }}<span class="block text-xs text-ink-3">{{ CADENCE[row.cadence] }}</span></template>
            <template #cell-amount="{ row }">
              <span class="font-semibold text-ink">{{ dollars(row.estimated_amount) }}</span>
              <span v-if="row.amount == null" class="block text-xs text-ink-3">Average of real bills</span>
            </template>
            <template #cell-actions="{ row }">
              <RowActions always :actions="[{ icon: 'edit', title: `Edit ${row.name}`, click: () => (billForm = { bill: row }) }, { icon: 'trash', title: `Delete ${row.name}`, danger: true, click: () => removeBill(row) }]" />
            </template>
            <template #empty><EmptyState icon="calendar-check" title="No bills yet" text="Add rent and regular bills to see what is due and project the balance." small /></template>
          </DataTable>
        </Card>
        <Card title="Regular income" sub="Pay that arrives on a schedule." icon="trending" flush>
          <template #actions><Btn size="sm" icon="plus" @click="incomeForm = { income: null }">Add income</Btn></template>
          <DataTable :columns="incomeCols" :rows="incomeRows" bare>
            <template #cell-name="{ row }">
              <span class="font-medium text-ink">{{ row.name }}</span>
              <Badge v-if="!row.is_active" tone="gray" class="ml-2">Paused</Badge>
              <span class="mt-0.5 block text-xs text-ink-3">{{ row.when }}{{ row.who ? `, paid to ${row.who}` : '' }}</span>
            </template>
            <template #cell-amount="{ row }"><span class="font-semibold text-ink">{{ dollars(row.amount) }}</span></template>
            <template #cell-actions="{ row }">
              <RowActions always :actions="[{ icon: 'edit', title: `Edit ${row.name}`, click: () => (incomeForm = { income: row }) }, { icon: 'trash', title: `Delete ${row.name}`, danger: true, click: () => removeIncome(row) }]" />
            </template>
            <template #empty><EmptyState icon="trending" title="No regular income yet" text="Add a salary so projections know when pay arrives." small /></template>
          </DataTable>
        </Card>
      </div>
    </template>

    <BillForm v-if="billForm" :bill="billForm.bill" :members="d.members" :merchants="merchantNames" @close="billForm = null" @saved="saved" />
    <IncomeForm v-if="incomeForm" :income="incomeForm.income" :members="d.members" @close="incomeForm = null" @saved="saved" />
  </DataFrame>
</template>
