<script setup>
/**
 * Frame for a page that loads from the API: the page header, the shared period bar, and the loading and error states.
 * The default slot is the page body and renders once there is data.
 *   const load = useLoad(() => api.get('/expenses', params.value), { watch: params })
 *   <DataFrame title="Expenses" sub="..." :crumbs="['Money', 'Expenses']" :load="load"> body uses load.data.value </DataFrame>
 * load: what useLoad() returned. period: 'full' (dates and account, default) | 'account' | 'none'.
 * Slots: #actions and #badges go to the page header; #above renders between the header and the period bar.
 */
import { onMounted } from 'vue'
import { loadMeta, meta } from '@/stores/meta'
import PeriodBar from './PeriodBar.vue'

defineProps({ title: String, sub: String, crumbs: Array, load: { type: Object, required: true }, period: { type: String, default: 'full' } })
onMounted(() => loadMeta().catch(() => { /* the page's own error state covers a dead backend */ }))
</script>
<template>
  <PageHeader :title="title" :sub="sub" :crumbs="crumbs">
    <template v-if="$slots.badges" #badges><slot name="badges" /></template>
    <template v-if="$slots.actions" #actions><slot name="actions" /></template>
  </PageHeader>
  <slot name="above" />
  <PeriodBar v-if="period !== 'none' && meta.ready" :dates="period === 'full'" />
  <Card v-if="load.status.value === 'error'">
    <EmptyState icon="alert-triangle" title="This page did not load" :text="load.error.value?.message || 'Something went wrong.'">
      <template #actions><Btn icon="refresh" @click="load.reload()">Try again</Btn></template>
    </EmptyState>
  </Card>
  <div v-else-if="load.status.value !== 'ready'" class="flex flex-col gap-4" aria-busy="true">
    <div class="grid grid-cols-2 gap-4 lg:grid-cols-4"><Skeleton v-for="i in 4" :key="i" variant="rect" height="92px" /></div>
    <Card><Skeleton variant="row" :rows="6" :cols="5" label="Loading" /></Card>
  </div>
  <div v-else :class="['transition-opacity', load.refreshing.value ? 'opacity-60' : '']" :aria-busy="load.refreshing.value">
    <Alert v-if="load.error.value" tone="red" title="Could not refresh" class="mb-4">{{ load.error.value.message }} Showing the last figures loaded.</Alert>
    <slot />
  </div>
</template>
