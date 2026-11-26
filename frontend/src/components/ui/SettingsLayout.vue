<script setup>
/**
 * Frame for every settings page: shared settings nav + header + body.
 * <SettingsLayout active="sla_targets" title="Response SLAs" sub="...">
 *   <template #badges>...</template><template #actions><Btn variant="primary">Save</Btn></template>
 *   body
 * </SettingsLayout>
 */
import { computed } from 'vue'
import SubnavLayout from './SubnavLayout.vue'
import PageHeader from './PageHeader.vue'
import { SETTINGS_NAV } from '@/lib/nav'
const props = defineProps({ active: String, title: String, sub: String, crumbs: Array })
const group = computed(() => SETTINGS_NAV.find((g) => g.items.some((i) => i.key === props.active)))
const crumbs = computed(() => props.crumbs || [['Settings', '/settings'], ...(group.value ? [group.value.heading] : []), props.title])
</script>
<template>
  <SubnavLayout :groups="SETTINGS_NAV" :active="active">
    <PageHeader :title="title" :sub="sub" :crumbs="crumbs">
      <template v-if="$slots.badges" #badges><slot name="badges" /></template>
      <template v-if="$slots.actions" #actions><slot name="actions" /></template>
    </PageHeader>
    <slot />
  </SubnavLayout>
</template>
