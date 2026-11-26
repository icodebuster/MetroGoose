<script setup>
/**
 * Week / fortnight / month / year switch shared by the run-rate and estimator pages. v-model is the key.
 * <PeriodSwitch v-model="per" />   Use perPeriod(weekly, per) from lib/money to rescale a weekly figure.
 */
const model = defineModel({ type: String, default: 'week' })
const ITEMS = [{ key: 'week', label: 'Week' }, { key: 'fortnight', label: 'Fortnight' }, { key: 'month', label: 'Month' }, { key: 'year', label: 'Year' }]
</script>
<template>
  <Segmented v-model="model" :items="ITEMS" size="sm" aria-label="Show amounts per" />
</template>
