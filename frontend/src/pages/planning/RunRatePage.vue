<script setup>
/**
 * Weekly living costs against regular income. Fixed costs come from the bill schedule, variable costs are averaged
 * from real spending since the averaging start date. The period switch rescales every figure on the page.
 */
import { computed, ref } from 'vue'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, dollars, dollars0, perPeriod } from '@/lib/money'
import PeriodSwitch from './_parts/PeriodSwitch.vue'

const load = useLoad(() => api.get('/planning/run-rate'))
const d = computed(() => load.data.value)
const per = ref('week')
const PER_LABEL = { week: 'a week', fortnight: 'a fortnight', month: 'a month', year: 'a year' }
const amt = (weekly) => dollars(perPeriod(weekly || 0, per.value))
const t = computed(() => d.value?.totals || {})
const members = computed(() => (d.value?.coverage || []).map((c) => c.member))

const fixedCols = [
  { key: 'item', label: 'Fixed cost', class: 'min-w-[180px]' },
  { key: 'who', label: 'Paid by', class: 'max-sm:hidden' },
  { key: 'note', label: 'How it is worked out', class: 'max-lg:hidden' },
  { key: 'amount', label: 'Amount', align: 'right' },
]
const fixedRows = computed(() => [
  ...(d.value?.fixed || []).map((f, i) => ({ id: `f${i}`, item: f.item, who: f.who || '-', note: f.note || f.basis, basis: f.basis, scheduled: f.id != null, amount: amt(f.weekly) })),
  { id: 'total', item: 'Total fixed', who: '', note: '', amount: amt(t.value.fixed), _total: true },
])

const variableCols = computed(() => [
  { key: 'item', label: 'Variable cost', class: 'min-w-[150px]' },
  ...members.value.map((m) => ({ key: `m:${m}`, label: m, align: 'right', class: 'max-md:hidden' })),
  { key: 'stores', label: 'Mostly at', class: 'max-lg:hidden' },
  { key: 'amount', label: 'Amount', align: 'right' },
])
const variableRows = computed(() => {
  const rows = (d.value?.variable || []).map((v) => {
    const row = { id: `v${v.category_id}`, item: v.item, category_id: v.category_id, amount: amt(v.weekly),
      stores: v.stores.slice(0, 3).map(([name, w]) => `${name} ${dollars0(perPeriod(w, per.value))}`).join(', ') + (v.stores.length > 3 ? `, +${v.stores.length - 3} more` : '') }
    for (const m of members.value) row[`m:${m}`] = v.by_account[m] ? amt(v.by_account[m]) : ''
    return row
  })
  const total = { id: 'total', item: 'Total variable', stores: '', amount: amt(t.value.variable), _total: true }
  for (const m of members.value) total[`m:${m}`] = amt((d.value?.variable || []).reduce((s, v) => s + (v.by_account[m] || 0), 0))
  return [...rows, total]
})

// where one period's pay goes; a shortfall has no slice, so it is said in words above the bar
const split = computed(() => {
  const parts = [{ label: 'Fixed costs', value: perPeriod(t.value.fixed || 0, per.value), tone: 'blue' }, { label: 'Variable costs', value: perPeriod(t.value.variable || 0, per.value), tone: 'amber' }]
  if ((t.value.left || 0) > 0) parts.push({ label: 'Left over', value: perPeriod(t.value.left, per.value), tone: 'green' })
  return parts
})
const lines = computed(() => [
  ...(d.value?.fixed || []).map((f) => ({ label: f.item, value: perPeriod(f.weekly, per.value), tone: 'blue' })),
  ...(d.value?.variable || []).map((v) => ({ label: v.item, value: perPeriod(v.weekly, per.value), tone: 'amber' })),
].filter((l) => l.value > 0).sort((a, b) => b.value - a.value).slice(0, 10).map((l) => ({ ...l, display: dollars0(l.value) })))

const scenarioCols = [
  { key: 'line', label: '' },
  { key: 'all', label: 'Everything', align: 'right' },
  { key: 'noShop', label: 'Without shopping', align: 'right' },
  { key: 'diff', label: 'Difference', align: 'right', class: 'max-sm:hidden' },
]
const scenarioRows = computed(() => [
  { id: 'living', line: 'Living costs', all: amt(t.value.living), noShop: amt(t.value.living_no_shopping), diff: amt((t.value.living || 0) - (t.value.living_no_shopping || 0)) },
  { id: 'left', line: 'Left from income', all: amt(t.value.left), noShop: amt(t.value.left_no_shopping), diff: amt((t.value.left_no_shopping || 0) - (t.value.left || 0)), leftAll: t.value.left, leftNo: t.value.left_no_shopping },
])
const signClass = (n) => ((n || 0) < 0 ? 'text-red-700 dark:text-red-300' : 'text-emerald-700 dark:text-emerald-300')
</script>
<template>
  <DataFrame title="Run-rate" sub="What living costs each week, fortnight, month or year, against regular income." :crumbs="['Planning', 'Run-rate']" :load="load" period="none">
    <template #actions>
      <Btn icon="calculator" to="/estimator">Open the estimator</Btn>
    </template>
    <template v-if="d">
      <div class="mb-4 flex flex-wrap items-center gap-3">
        <span class="text-[13px] font-medium text-ink-2">Show amounts per</span>
        <PeriodSwitch v-model="per" />
      </div>

      <section aria-label="Totals" class="mb-6 grid grid-cols-1 gap-4 min-[440px]:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Regular income" :value="amt(t.income)" :hint="d.income.length === 1 ? d.income[0].item : `${d.income.length} sources`" icon="trending" tone="green" />
        <StatTile label="Fixed costs" :value="amt(t.fixed)" hint="Rent and scheduled bills" icon="calendar-check" tone="blue" />
        <StatTile label="Variable costs" :value="amt(t.variable)" :hint="`Average since ${day(d.average_from)}`" icon="activity" tone="amber" />
        <StatTile :label="t.left < 0 ? 'Short by' : 'Left over'" :hint="`After ${amt(t.living)} of living costs`" icon="dollar" :tone="t.left < 0 ? 'red' : 'green'">
          <span :class="signClass(t.left)">{{ amt(Math.abs(t.left)) }}</span>
        </StatTile>
      </section>

      <Alert tone="blue" title="How these figures are worked out" class="mb-6">
        Fixed costs use the bill schedule. Variable costs are averaged from real spending since {{ day(d.average_from) }}, each account over the weeks its own statements cover:
        <template v-for="(c, i) in d.coverage" :key="c.member"><span v-if="i">, </span>{{ c.member }} {{ c.weeks }} weeks (to {{ day(c.covered_to) }})</template>.
        One-time costs are left out, and so are receipts still awaiting their bank statement, so an account that is behind does not inflate the average.
      </Alert>

      <div class="mb-6 grid items-start gap-4 lg:grid-cols-2">
        <ChartCard :title="`Where the income goes in ${PER_LABEL[per]}`" icon="pie">
          <Alert v-if="t.left < 0" tone="red" class="mb-4">Living costs are {{ amt(-t.left) }} more than regular income, so nothing is left over.</Alert>
          <SegmentBar :data="split" :format="dollars0" total total-label="Regular income and what it covers" />
        </ChartCard>
        <ChartCard title="Largest lines" :sub="`Per ${per}`" icon="bar-chart">
          <HBarChart :data="lines" :label-width="132" :value-width="72" />
          <template #footer>Blue lines are fixed, amber lines are variable.</template>
        </ChartCard>
      </div>

      <div class="mb-6 grid items-start gap-4 xl:grid-cols-2">
        <DataTable :columns="fixedCols" :rows="fixedRows">
          <template #cell-item="{ row }">
            <span :class="row._total ? '' : 'font-medium text-ink'">{{ row.item }}</span>
            <Badge v-if="!row._total && !row.scheduled" tone="amber" class="ml-2">Not scheduled</Badge>
            <span v-if="!row._total" class="mt-0.5 block text-xs text-ink-3 lg:hidden">{{ row.note }}</span>
          </template>
          <template #cell-who="{ row }">{{ row.who }}</template>
          <template #cell-note="{ row }">{{ row.note }}</template>
          <template #footer><span>Edit amounts and dates under <TextLink to="/bills">Bills and projections</TextLink>.</span></template>
        </DataTable>
        <DataTable :columns="variableCols" :rows="variableRows">
          <template #cell-item="{ row }">
            <RouterLink v-if="!row._total" :to="`/expenses/categories/${row.category_id}`" class="font-medium text-ink outline-none hover:underline focus-visible:underline">{{ row.item }}</RouterLink>
            <template v-else>{{ row.item }}</template>
          </template>
          <template #cell-stores="{ row }">{{ row.stores }}</template>
          <template v-for="m in members" :key="m" #[`cell-m:${m}`]="{ row }">{{ row[`m:${m}`] }}</template>
          <template #footer><span>Averages since {{ day(d.average_from) }}. Open a category to see its transactions.</span></template>
        </DataTable>
      </div>

      <Card title="With and without shopping" sub="General shopping is usually the most optional variable cost." icon="compare" flush>
        <DataTable :columns="scenarioCols" :rows="scenarioRows" bare>
          <template #cell-line="{ row }"><span class="font-medium text-ink">{{ row.line }}</span></template>
          <template #cell-diff="{ row }">{{ row.diff }}</template>
          <template #cell-all="{ row }"><span :class="row.id === 'left' ? signClass(row.leftAll) : ''">{{ row.all }}</span></template>
          <template #cell-noShop="{ row }"><span :class="row.id === 'left' ? signClass(row.leftNo) : ''">{{ row.noShop }}</span></template>
        </DataTable>
      </Card>
    </template>
  </DataFrame>
</template>
