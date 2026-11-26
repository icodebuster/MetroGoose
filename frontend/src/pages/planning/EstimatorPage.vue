<script setup>
/**
 * What-if calculator. It starts from the run-rate (regular income, scheduled bills, average variable spending); change any
 * line, add your own, and see what would be left. Nothing is saved to the database: edits last for this browser session.
 */
import { computed, reactive, ref, watch } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'
import { useLoad } from '@/composables/useLoad'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, dollars, perPeriod, signed } from '@/lib/money'
import PeriodSwitch from './_parts/PeriodSwitch.vue'

const KEY = 'metrogoose.estimator'
const GROUPS = [
  { key: 'income', title: 'Income', sub: 'Regular pay', icon: 'trending', add: 'Add income' },
  { key: 'fixed', title: 'Fixed costs', sub: 'Rent and scheduled bills', icon: 'calendar-check', add: 'Add fixed cost' },
  { key: 'variable', title: 'Variable costs', sub: 'Average spending by category', icon: 'activity', add: 'Add variable cost' },
]
const per = ref('week')
// every amount is held per week; the period switch only changes how it is typed and shown
const lines = reactive({ income: [], fixed: [], variable: [] })
const baseline = ref(null)
let nextId = 1

function fromRunRate(rr) {
  const mk = (group, label, weekly, who) => ({ id: `${group}:${label}`, label, weekly, base: weekly, who: who || '', custom: false })
  return {
    income: rr.income.map((i) => mk('income', i.item, i.weekly, i.who)),
    fixed: rr.fixed.map((f) => mk('fixed', f.item, f.weekly, f.who)),
    variable: rr.variable.map((v) => mk('variable', v.item, v.weekly, Object.keys(v.by_account).join(' and '))),
  }
}
function readSaved() {
  try { const v = JSON.parse(sessionStorage.getItem(KEY) || 'null'); return v && typeof v === 'object' ? v : null } catch { return null }
}
function apply(next) { for (const g of GROUPS) lines[g.key] = next[g.key] }

const load = useLoad(async () => {
  const rr = await api.get('/planning/run-rate')
  baseline.value = rr
  const fresh = fromRunRate(rr)
  const saved = readSaved()
  if (saved?.lines) {
    // keep the user's amounts, but refresh each line's baseline so "was" stays true after new statements are imported
    for (const g of GROUPS) {
      const kept = Array.isArray(saved.lines[g.key]) ? saved.lines[g.key] : []
      fresh[g.key] = [
        ...fresh[g.key].map((l) => { const s = kept.find((k) => k.id === l.id); return s && Number.isFinite(s.weekly) ? { ...l, weekly: s.weekly } : l }),
        ...kept.filter((k) => k.custom && typeof k.label === 'string').map((k) => ({ id: k.id, label: k.label, weekly: Number(k.weekly) || 0, base: null, who: '', custom: true })),
      ]
    }
    if (['week', 'fortnight', 'month', 'year'].includes(saved.per)) per.value = saved.per
  }
  nextId = Math.max(0, ...GROUPS.flatMap((g) => fresh[g.key].filter((l) => l.custom).map((l) => Number(String(l.id).split('#')[1]) || 0))) + 1
  apply(fresh)
  return rr
})
watch([lines, per], () => {
  if (!baseline.value) return
  try { sessionStorage.setItem(KEY, JSON.stringify({ per: per.value, lines })) } catch { /* storage unavailable */ }
}, { deep: true })

const factor = computed(() => perPeriod(1, per.value))
const shown = (l) => Math.round(l.weekly * factor.value * 100) / 100
const setAmount = (l, v) => { l.weekly = v == null || !Number.isFinite(v) ? 0 : Math.max(0, v) / factor.value }
const changed = (l) => l.custom || Math.abs(l.weekly - l.base) > 0.004
const anyChanged = computed(() => GROUPS.some((g) => lines[g.key].some(changed)))

function addLine(group) { lines[group].push({ id: `${group}#${nextId++}`, label: '', weekly: 0, base: null, who: '', custom: true }) }
function removeLine(group, l) { lines[group] = lines[group].filter((x) => x !== l) }
function resetLine(l) { l.weekly = l.base }
function resetAll() {
  if (!baseline.value) return
  apply(fromRunRate(baseline.value))
  toast('Reset to the averages')
}

const sum = (group) => lines[group].reduce((s, l) => s + (Number(l.weekly) || 0), 0)
const totals = computed(() => {
  const income = sum('income'), fixed = sum('fixed'), variable = sum('variable')
  return { income, fixed, variable, costs: fixed + variable, left: income - fixed - variable }
})
const base = computed(() => baseline.value?.totals || {})
const PERIODS = [['week', 'Per week'], ['fortnight', 'Per fortnight'], ['month', 'Per month'], ['year', 'Per year']]
// a phone has room for two periods: the week and the month
const resultCols = [{ key: 'line', label: '' }, ...PERIODS.map(([key, label]) => ({ key, label, align: 'right', class: key === 'fortnight' || key === 'year' ? 'max-sm:hidden' : '' }))]
const resultRows = computed(() => {
  const row = (id, line, weekly, extra = {}) => ({ id, line, weekly, ...Object.fromEntries(PERIODS.map(([k]) => [k, dollars(perPeriod(weekly, k))])), ...extra })
  return [
    row('income', 'Income', totals.value.income),
    row('fixed', 'Fixed costs', totals.value.fixed),
    row('variable', 'Variable costs', totals.value.variable),
    row('costs', 'Total costs', totals.value.costs),
    row('left', totals.value.left < 0 ? 'Short by' : 'Left over', totals.value.left, { _total: true }),
  ]
})
const signClass = (n) => ((n || 0) < 0 ? 'text-red-700 dark:text-red-300' : 'text-emerald-700 dark:text-emerald-300')
const delta = computed(() => totals.value.left - (base.value.left || 0))
const split = computed(() => {
  const parts = [{ label: 'Fixed costs', value: perPeriod(totals.value.fixed, per.value), tone: 'blue' }, { label: 'Variable costs', value: perPeriod(totals.value.variable, per.value), tone: 'amber' }]
  if (totals.value.left > 0) parts.push({ label: 'Left over', value: perPeriod(totals.value.left, per.value), tone: 'green' })
  return parts
})
</script>
<template>
  <DataFrame title="Cost estimator" sub="Change income or any cost line and see what would be left." :crumbs="['Planning', 'Cost estimator']" :load="load" period="none">
    <template #actions>
      <Btn icon="undo" :disabled="!anyChanged" @click="resetAll">Reset to averages</Btn>
    </template>
    <template v-if="baseline">
      <div class="mb-4 flex flex-wrap items-center gap-3">
        <span class="text-[13px] font-medium text-ink-2">Enter and show amounts per</span>
        <PeriodSwitch v-model="per" />
        <span class="text-xs text-ink-3">Starting figures are the run-rate: bills as scheduled, variable costs averaged since {{ day(baseline.average_from) }}. Edits stay in this browser until you close it.</span>
      </div>

      <div class="mb-6 grid items-start gap-4 xl:grid-cols-3">
        <Card v-for="g in GROUPS" :key="g.key" :title="g.title" :sub="g.sub" :icon="g.icon">
          <template #actions><span class="num text-[13.5px] font-semibold text-ink">{{ dollars(perPeriod(sum(g.key), per)) }}</span></template>
          <ul class="flex flex-col gap-3">
            <li v-for="l in lines[g.key]" :key="l.id" class="flex items-start gap-2">
              <div class="min-w-0 flex-1">
                <label v-if="l.custom" class="block"><span class="sr-only">Name of a new line in {{ g.title }}</span><TextInput v-model="l.label" placeholder="Name this line" size="sm" /></label>
                <template v-else>
                  <div class="truncate pt-1.5 text-[13.5px] font-medium text-ink">{{ l.label }}</div>
                  <div class="text-xs text-ink-3">
                    <template v-if="changed(l)">Was {{ dollars(perPeriod(l.base, per)) }} · <TextLink @click="resetLine(l)">Reset</TextLink></template>
                    <template v-else>{{ l.who || 'Average' }}</template>
                  </div>
                </template>
              </div>
              <MoneyInput :model-value="shown(l)" :min="0" width="132px" size="sm" :aria-label="`${l.label || 'New line'}, amount per ${per}`" @update:model-value="(v) => setAmount(l, v)" />
              <Btn v-if="l.custom" variant="ghost" size="sm" icon="trash" :title="`Remove ${l.label || 'this line'}`" @click="removeLine(g.key, l)" />
              <span v-else class="w-8 shrink-0" aria-hidden="true" />
            </li>
            <li v-if="!lines[g.key].length" class="text-[13px] text-ink-3">No lines yet.</li>
          </ul>
          <template #footer><Btn size="sm" variant="ghost" icon="plus" @click="addLine(g.key)">{{ g.add }}</Btn></template>
        </Card>
      </div>

      <div class="grid items-start gap-4 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Card title="Result" sub="The same plan at every period." icon="calculator" flush>
          <DataTable :columns="resultCols" :rows="resultRows" bare>
            <template #cell-line="{ row }"><span :class="row._total ? '' : 'font-medium text-ink'">{{ row.line }}</span></template>
            <template v-for="[k] in PERIODS" :key="k" #[`cell-${k}`]="{ row }">
              <span v-if="row.id === 'left'" :class="signClass(row.weekly)">{{ dollars(Math.abs(perPeriod(row.weekly, k))) }}</span>
              <template v-else>{{ row[k] }}</template>
            </template>
          </DataTable>
        </Card>
        <Card :title="totals.left < 0 ? 'Costs are more than income' : 'What is left'" icon="dollar">
          <p class="num text-[28px] font-semibold leading-9 tracking-[-0.01em]" :class="signClass(totals.left)">{{ dollars(Math.abs(perPeriod(totals.left, per))) }}
            <span class="text-[13.5px] font-medium text-ink-3">{{ totals.left < 0 ? 'short' : 'left' }} per {{ per }}</span>
          </p>
          <p class="mb-4 mt-1 text-[13px] text-ink-3">
            <template v-if="Math.abs(delta) > 0.004">{{ signed(perPeriod(delta, per)) }} per {{ per }} against the averages ({{ dollars(perPeriod(base.left || 0, per)) }}).</template>
            <template v-else>The same as the averages. Change a line to see the difference.</template>
          </p>
          <SegmentBar :data="split" :format="(n) => dollars(n)" total :total-label="`Income per ${per} and what it covers`" />
        </Card>
      </div>
    </template>
  </DataFrame>
</template>
