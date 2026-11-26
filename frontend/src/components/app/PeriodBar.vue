<script setup>
/**
 * The shared period and account filter above every money page. It edits the one choice in stores/period.js.
 * <PeriodBar />              dates and account
 * <PeriodBar :dates="false" />   account only (pages that always use all dates)
 */
import { computed } from 'vue'
import { meta } from '@/stores/meta'
import { usePeriod } from '@/stores/period'
import { day } from '@/lib/money'

defineProps({ dates: { type: Boolean, default: true } })
const { period, isFiltered, reset } = usePeriod()

const accounts = computed(() => [{ key: 'all', label: 'All accounts' }, ...meta.accounts.map((a) => ({ key: String(a.id), label: a.member }))])
const cover = computed(() => meta.coverage || {})
// presets end at the last day any statement covers, so "This month" is never mostly empty future days
const presets = computed(() => {
  const max = cover.value.max_date
  if (!max) return true
  const [y, m] = max.split('-').map(Number)
  const iso = (yy, mm, dd) => `${yy}-${String(mm).padStart(2, '0')}-${String(dd).padStart(2, '0')}`
  const prev = m === 1 ? [y - 1, 12] : [y, m - 1]
  const lastDay = (yy, mm) => new Date(yy, mm, 0).getDate()
  const list = [
    { label: 'This month', from: iso(y, m, 1), to: max },
    { label: 'Last month', from: iso(prev[0], prev[1], 1), to: iso(prev[0], prev[1], lastDay(prev[0], prev[1])) },
  ]
  if (cover.value.average_from) list.push({ label: `Since ${day(cover.value.average_from)}`, from: cover.value.average_from, to: max })
  if (cover.value.min_date) list.push({ label: 'Everything loaded', from: cover.value.min_date, to: max })
  return list
})
const behind = computed(() => meta.accounts.filter((a) => a.behind))
</script>
<template>
  <div class="mb-6 flex flex-wrap items-center gap-3 rounded-card border border-line bg-surface px-4 py-3 shadow-xs">
    <div v-if="dates" class="w-full sm:w-[280px]">
      <DateRangeInput v-model="period.range" placeholder="All dates" :presets="presets" :min="cover.min_date" :max="cover.max_date" aria-label="Period" />
    </div>
    <Segmented v-if="accounts.length > 2" v-model="period.account" :items="accounts" size="sm" />
    <Btn v-if="isFiltered" variant="ghost" size="sm" icon="x" @click="reset">Clear</Btn>
    <p class="ml-auto text-xs text-ink-3">
      <template v-for="(a, i) in meta.accounts" :key="a.id"><span v-if="i"> · </span>{{ a.member }} to {{ day(a.covered_to) }}</template>
      <Tooltip v-if="behind.length" :text="`${behind.map((a) => a.member).join(' and ')}'s statements end earlier, so recent weeks are missing some of that account's spending. Upload a newer statement in Import.`">
        <Badge tone="amber" class="ml-2">Coverage differs</Badge>
      </Tooltip>
    </p>
  </div>
</template>
