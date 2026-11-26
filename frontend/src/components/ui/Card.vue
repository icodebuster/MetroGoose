<script setup>
/**
 * <Card title="Company details" sub="..." icon="building" :flush="false">
 *   <template #actions><Btn size="sm">Edit</Btn></template>
 *   body...
 *   <template #footer>...</template>
 * </Card>
 * flush: body without padding (tables, lists). tight: smaller padding. bordered: line under header.
 */
import Icon from './Icon.vue'
defineProps({ title: String, sub: String, icon: String, flush: Boolean, tight: Boolean, bordered: Boolean, accent: Boolean })
</script>
<template>
  <section :class="['min-w-0 rounded-xl border border-line bg-surface shadow-xs', accent && 'border-t-[3px] border-t-brand-500', flush && 'overflow-hidden']">
    <div v-if="title || $slots.title || $slots.actions" :class="['flex items-start gap-3 px-5 pt-[18px]', (bordered || !$slots.default) && 'pb-4', bordered && 'border-b border-line']">
      <div v-if="icon" class="grid size-9 shrink-0 place-items-center rounded-[10px] bg-surface-3 text-ink-2"><Icon :name="icon" /></div>
      <div class="min-w-0 flex-1">
        <h3 class="flex items-center gap-2 text-[15px] font-semibold leading-[22px] text-ink"><slot name="title">{{ title }}</slot></h3>
        <p v-if="sub || $slots.sub" class="mt-0.5 text-[13px] leading-[18px] text-ink-3"><slot name="sub">{{ sub }}</slot></p>
      </div>
      <div v-if="$slots.actions" class="flex items-center gap-2"><slot name="actions" /></div>
    </div>
    <div v-if="$slots.default" :class="flush ? '' : tight ? 'px-5 pb-4 pt-3' : 'px-5 pb-5 pt-4'"><slot /></div>
    <div v-if="$slots.footer" class="flex items-center gap-2 rounded-b-xl border-t border-line bg-surface-2 px-5 py-3.5"><slot name="footer" /></div>
  </section>
</template>
