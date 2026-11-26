<script setup>
/**
 * <PageHeader :crumbs="[['Companies','/companies'],'Northwind']" title="Northwind Services" sub="..." :meta="[['map-pin','Sydney NSW']]">
 *   <template #avatar><Avatar .../></template>
 *   <template #badges><StatusBadge text="Inactive"/></template>
 *   <template #actions><Btn variant="primary">Save</Btn></template>
 * </PageHeader>
 */
import Crumbs from './Crumbs.vue'
import { inject } from 'vue'
import Icon from './Icon.vue'
import RequiredNote from './RequiredNote.vue'
defineProps({ title: String, sub: String, crumbs: Array, meta: Array })
const formMeta = inject('formMeta', null)
</script>
<template>
  <Crumbs v-if="crumbs" :items="crumbs" />
  <header class="mb-6 flex flex-wrap items-start gap-4">
    <div class="flex min-w-[280px] flex-1 items-start gap-4">
      <slot name="avatar" />
      <div class="min-w-0 flex-1">
        <div class="flex flex-wrap items-center gap-2.5">
          <h1 class="text-2xl font-semibold tracking-[-0.02em] text-ink"><slot name="title">{{ title }}</slot></h1>
          <slot name="badges" />
        </div>
        <p v-if="sub || $slots.sub" class="mt-1 max-w-[760px] text-sm text-ink-3"><slot name="sub">{{ sub }}</slot></p>
        <RequiredNote v-if="formMeta?.required" class="mt-1.5" />
        <div v-if="meta || $slots.meta" class="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5 text-[13px] text-ink-3">
          <span v-for="(m, i) in meta" :key="i" class="inline-flex items-center gap-1.5 [&_svg]:size-[15px] [&_svg]:text-ink-4">
            <template v-if="Array.isArray(m)"><Icon :name="m[0]" />{{ m[1] }}</template><template v-else>{{ m }}</template>
          </span>
          <slot name="meta" />
        </div>
      </div>
    </div>
    <div v-if="$slots.actions" class="flex flex-wrap items-center gap-2"><slot name="actions" /></div>
  </header>
</template>
