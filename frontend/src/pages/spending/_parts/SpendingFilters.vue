<script setup>
/** The filters every Coles spending page shares (stores/spending.js): dates, person, store and category group. */
import { computed } from 'vue'
import { useSpending } from '@/stores/spending'
import { dateFull } from '@/lib/spending/format'

const { db, filters, resetFilters, isFiltered } = useSpending()

const first = computed(() => db.value?.invoices[0]?.purchase_date)
const last = computed(() => db.value?.invoices[db.value.invoices.length - 1]?.purchase_date)
const members = computed(() => (db.value?.members || []).map((m) => ({ label: m.display_name, value: m.member_id })))
const stores = computed(() => (db.value?.stores || []).map((s) => ({ label: s.store_name, value: s.store_id })))
const groups = computed(() => [...new Set((db.value?.categories || []).map((c) => c.group_name))])

const rangeText = computed(() => {
  const r = filters.range
  if (r?.[0] && r?.[1]) return r[0] === r[1] ? dateFull(r[0]) : `${dateFull(r[0])} to ${dateFull(r[1])}`
  return first.value ? `All receipts: ${dateFull(first.value)} to ${dateFull(last.value)}` : ''
})
</script>
<template>
  <section aria-label="Filters" class="mb-6 flex flex-wrap items-center gap-2.5">
    <DateRangeInput v-model="filters.range" placeholder="All dates" :min="first" :max="last" width="250px" class="max-sm:!w-full" />
    <SelectInput v-if="members.length > 1" v-model="filters.memberId" :options="members" placeholder="Everyone" icon="user" clearable width="180px" class="max-sm:!w-full" />
    <SelectInput v-if="stores.length > 1" v-model="filters.storeId" :options="stores" placeholder="All stores" icon="building" clearable width="240px" class="max-sm:!w-full" />
    <SelectInput v-model="filters.group" :options="groups" placeholder="All groups" icon="layers" clearable width="210px" class="max-sm:!w-full" />
    <Btn v-if="isFiltered" variant="ghost" icon="x" @click="resetFilters">Clear filters</Btn>
    <p class="num text-[13px] text-ink-3 sm:ml-auto">{{ rangeText }}</p>
  </section>
</template>
