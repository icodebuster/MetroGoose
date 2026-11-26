<script setup>
/**
 * The bank section: each account with its balance and how far its statements go, the balance over time,
 * and every statement PDF that has been imported.
 */
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/lib/api'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { meta, reloadMeta } from '@/stores/meta'
import { pdfFile, viewFiles } from '@/lib/ui'
import { usePeriod } from '@/stores/period'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, dayShort, dollars, dollars0 } from '@/lib/money'

const load = useLoad(async () => {
  const [imports, txns] = await Promise.all([api.get('/imports'), api.get('/transactions'), reloadMeta()])
  return { statements: imports.filter((i) => i.kind === 'bank_statement'), txns: txns.data }
})
const accounts = computed(() => meta.accounts)
const router = useRouter()
const { period } = usePeriod()
// the transactions page follows the shared account filter, so set it and go
function seeTransactions(a) { period.account = String(a.id); router.push('/transactions') }
// The stored statement PDF opens in the viewer, which steps through the other statements listed.
function viewFile(row) {
  const withFile = statements.rows.value.filter((r) => r.has_file)
  viewFiles(withFile.map((r) => pdfFile(r.id, r.file_name, [r.account, r.period_to && `to ${day(r.period_to)}`].filter(Boolean).join(', '))), withFile.indexOf(row))
}
const combined = computed(() => accounts.value.reduce((s, a) => s + a.balance, 0))
const behind = computed(() => accounts.value.filter((a) => a.behind))
const latest = computed(() => meta.coverage?.max_date)
const bsb = (s) => (s && s.length === 6 ? `${s.slice(0, 3)}-${s.slice(3)}` : s || '-')
const countFor = (id) => (load.data.value?.txns || []).filter((t) => t.account_id === id).length

/* ---- balance over time: the last balance of each day, carried forward to the next day with a transaction ---- */
const chart = computed(() => {
  const txns = load.data.value?.txns || []
  const lastOfDay = new Map() // `${account}|${date}` -> balance; rows arrive newest first, so the first seen is the day's last
  for (const t of txns) { const k = `${t.account_id}|${t.date}`; if (!lastOfDay.has(k)) lastOfDay.set(k, t.balance) }
  const dates = [...new Set(txns.map((t) => t.date))].sort()
  const series = accounts.value.map((a, i) => {
    let last = null
    const data = dates.map((d) => {
      const v = lastOfDay.get(`${a.id}|${d}`)
      if (v != null) last = v
      return a.covered_to && d > a.covered_to ? null : last // the line stops where the statements stop
    })
    return { label: a.member, data, tone: ['teal', 'violet', 'amber', 'blue'][i] }
  })
  return { labels: dates.map(dayShort), series, dates }
})
const chartCols = computed(() => [{ key: 'date', label: 'Date' }, ...accounts.value.map((a) => ({ key: `a${a.id}`, label: a.member, align: 'right', format: (v) => (v == null ? '-' : dollars(v)) }))])
const chartRows = computed(() => chart.value.dates.map((d, i) => ({ date: day(d), ...Object.fromEntries(accounts.value.map((a, ai) => [`a${a.id}`, chart.value.series[ai].data[i]])) })).reverse())

const statements = useTable({
  key: '/accounts/statements',
  rows: () => load.data.value?.statements || [],
  columns: [
    { key: 'file_name', label: 'File', sort: true, class: 'sm:min-w-[220px]' },
    { key: 'account', label: 'Account', sort: true, class: 'max-sm:hidden' },
    { key: 'period', label: 'Period', sort: (r) => r.period_to, nowrap: true, class: 'max-md:hidden', csv: (r) => `${r.period_from || ''} to ${r.period_to || ''}` },
    { key: 'rows_new', label: 'New rows', align: 'right', sort: true },
    { key: 'rows_duplicate', label: 'Already loaded', align: 'right', sort: true, class: 'max-lg:hidden' },
    { key: 'created_at', label: 'Imported', sort: true, nowrap: true, class: 'max-xl:hidden' },
    { key: 'open', label: '', align: 'right', width: '88px', csv: () => '' },
  ],
  search: (r) => `${r.file_name} ${r.account || ''} ${r.message || ''}`,
  views: [
    { key: 'all', label: 'All statements', match: () => true },
    { key: 'imported', label: 'Imported', match: (r) => r.status === 'imported' },
    { key: 'rejected', label: 'Rejected', match: (r) => r.status === 'rejected' },
  ],
  sort: { key: 'period', dir: 'desc' },
  pageSize: 10,
})
</script>
<template>
  <DataFrame title="Accounts" sub="Bank accounts, their balances and the statements loaded for each." :crumbs="['Money', 'Accounts']" :load="load" period="none">
    <template #actions>
      <Btn icon="settings" to="/settings/household">Manage accounts</Btn>
      <Btn variant="primary" icon="upload" to="/import">Import a statement</Btn>
    </template>
    <template v-if="load.data.value">
      <Alert v-if="behind.length" tone="amber" :title="`${behind.map((a) => a.member).join(' and ')}'s statements end earlier`" class="mb-6">
        The latest statement loaded runs to {{ day(latest) }}.
        <template v-for="a in behind" :key="a.id"> {{ a.member }}'s account is only loaded to {{ day(a.covered_to) }}, so its balance and recent spending are out of date.</template>
        <div><Btn size="sm" icon="upload" to="/import" class="mt-3">Import a newer statement</Btn></div>
      </Alert>

      <section aria-label="Balances" class="mb-6 grid items-start gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Card v-for="a in accounts" :key="a.id" :title="`${a.member} · ${a.bank}`" :sub="a.account_type || 'Bank account'" icon="building">
          <template #actions>
            <Badge v-if="a.behind" tone="amber" dot>Behind</Badge>
            <Badge v-else-if="a.covered_to" tone="green" dot>Up to date</Badge>
            <Badge v-else tone="gray">No statements</Badge>
          </template>
          <p class="num text-[28px] font-semibold leading-9 tracking-[-0.01em] text-ink">{{ dollars(a.balance) }}</p>
          <p class="mb-4 text-[13px] text-ink-3">{{ a.covered_to ? `Closing balance on ${day(a.covered_to)}` : 'Upload a statement to see the balance' }}</p>
          <KeyValueList>
            <KeyValue label="Account holder">{{ a.holder_name || '-' }}</KeyValue>
            <KeyValue label="BSB">{{ bsb(a.bsb) }}</KeyValue>
            <KeyValue label="Account number"><span class="num">..{{ a.number_last4 }}</span></KeyValue>
            <KeyValue label="Statements cover">{{ a.covered_from ? `${day(a.covered_from)} to ${day(a.covered_to)}` : '-' }}</KeyValue>
            <KeyValue label="Transactions loaded">{{ countFor(a.id) }}</KeyValue>
          </KeyValueList>
          <template #footer><TextLink @click="seeTransactions(a)">See {{ a.member }}'s transactions</TextLink></template>
        </Card>
        <Card title="Combined balance" sub="Every account, at its own latest statement" icon="dollar" accent>
          <p class="num text-[28px] font-semibold leading-9 tracking-[-0.01em] text-ink">{{ dollars(combined) }}</p>
          <p class="mb-4 text-[13px] text-ink-3">{{ accounts.length }} account{{ accounts.length === 1 ? '' : 's' }}</p>
          <SegmentBar v-if="combined > 0" :data="accounts.filter((a) => a.balance > 0).map((a) => ({ label: a.member, value: a.balance }))" :format="dollars0" />
          <p v-if="behind.length" class="mt-3 text-xs text-ink-3">Balances are from different days, so this is a guide, not a bank total.</p>
        </Card>
      </section>

      <ChartCard title="Balance over time" sub="Closing balance on each day with a transaction" icon="trending" class="mb-6" :columns="chartCols" :rows="chartRows" export-name="account-balances"
        :empty="!chart.dates.length" empty-text="No transactions loaded yet">
        <LineChart :labels="chart.labels" :series="chart.series" :format="dollars0" end-labels label="Account balance over time" />
        <template #footer>Each line stops where that account's statements stop.</template>
      </ChartCard>

      <SectionTitle title="Statements imported" :count="statements.total.value" />
      <div class="mb-3"><ViewChips :table="statements" /></div>
      <DataTable :columns="statements.columns.value" :rows="statements.pageRows.value" @sort="statements.setSort">
        <template #toolbar>
          <Toolbar v-model:q="statements.q.value" search="File or account">
            <template #right><TableControls :table="statements" export-name="statements" /></template>
          </Toolbar>
        </template>
        <template #cell-file_name="{ row }">
          <span class="flex items-center gap-2"><FileIcon :name="row.file_name" class="max-sm:hidden" /><span class="min-w-0 break-all font-medium text-ink">{{ row.file_name }}</span></span>
          <span class="mt-1 block text-xs text-ink-3 md:hidden"><span class="sm:hidden">{{ row.account || 'No account' }} · </span>{{ row.period_from ? `${day(row.period_from)} to ${day(row.period_to)}` : 'No period' }}</span>
          <span v-if="row.status === 'rejected'" class="mt-1 block text-xs text-red-700 dark:text-red-300">{{ row.message }}</span>
        </template>
        <template #cell-account="{ row }">{{ row.account || '-' }}<Badge v-if="row.status === 'rejected'" tone="red" class="ml-2">Rejected</Badge></template>
        <template #cell-period="{ row }">{{ row.period_from ? `${day(row.period_from)} to ${day(row.period_to)}` : '-' }}</template>
        <template #cell-rows_new="{ row }"><span class="font-semibold text-ink">{{ row.rows_new }}</span><span class="text-ink-3"> of {{ row.rows_total }}</span></template>
        <template #cell-created_at="{ row }">{{ day(row.created_at) }}<span v-if="row.uploaded_by" class="block text-xs text-ink-3">by {{ row.uploaded_by }}</span></template>
        <template #cell-open="{ row }">
          <TextLink v-if="row.has_file" :title="`View ${row.file_name}`" @click="viewFile(row)">View PDF</TextLink>
        </template>
        <template #empty>
          <EmptyState icon="upload" title="No statements here" text="Upload a CommBank transaction listing PDF to load an account.">
            <template #actions><Btn variant="primary" icon="upload" to="/import">Import a statement</Btn></template>
          </EmptyState>
        </template>
        <template #footer><Pager :table="statements" /></template>
      </DataTable>
    </template>
  </DataFrame>
</template>
