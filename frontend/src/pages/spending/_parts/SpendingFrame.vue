<script setup>
/**
 * Frame shared by the Coles spending pages: the page header, the loading and error states of the dataset,
 * and the shared filter row. The default slot is the page body and only renders once the data is there.
 * <SpendingFrame title="Invoices" sub="..." :crumbs="[...]">
 *   <template #badges>...</template><template #actions>...</template>
 *   body
 * </SpendingFrame>
 * filters: show the shared date / person / store / group filters (default true; the invoice detail page turns them off).
 */
import { onMounted } from 'vue'
import { useSpending } from '@/stores/spending'
import SpendingFilters from './SpendingFilters.vue'

defineProps({ title: String, sub: String, crumbs: Array, filters: { type: Boolean, default: true } })
const { status, error, load, reload } = useSpending()
onMounted(load)
const retry = () => reload().catch(() => { /* the error state stays on screen */ })
</script>
<template>
  <PageHeader :title="title" :sub="sub" :crumbs="crumbs">
    <template v-if="$slots.badges" #badges><slot name="badges" /></template>
    <template v-if="$slots.actions" #actions><slot name="actions" /></template>
  </PageHeader>
  <Card v-if="status === 'error'">
    <EmptyState icon="alert-triangle" title="The spending data did not load" :text="error?.message || 'Something went wrong.'">
      <template #actions><Btn icon="refresh" @click="retry">Try again</Btn></template>
    </EmptyState>
  </Card>
  <div v-else-if="status !== 'ready'" class="flex flex-col gap-4" aria-busy="true">
    <Skeleton variant="rect" height="88px" />
    <Card><Skeleton variant="row" :rows="6" :cols="5" label="Loading the spending data" /></Card>
  </div>
  <template v-else>
    <SpendingFilters v-if="filters" />
    <slot />
  </template>
</template>
