<script setup>
/** <Alert tone="amber" title="Marked inactive">Body text<template #actions><Btn size="sm">Fix</Btn></template></Alert> */
import { computed } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ tone: { type: String, default: 'blue' }, title: String, icon: String })
const T = {
  blue: 'border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/15 dark:text-blue-300',
  amber: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-500/30 dark:bg-amber-500/15 dark:text-amber-300',
  red: 'border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/15 dark:text-red-300',
  green: 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/15 dark:text-emerald-300',
  gray: 'border-line bg-surface-2 text-ink-2',
  violet: 'border-violet-200 bg-violet-50 text-violet-700 dark:border-violet-500/30 dark:bg-violet-500/15 dark:text-violet-300',
  teal: 'border-brand-200 bg-brand-50 text-brand-700',
}
const ic = computed(() => props.icon || { red: 'alert-circle', amber: 'alert-triangle', green: 'check-circle', violet: 'sparkles' }[props.tone] || 'info')
</script>
<template>
  <div :class="['flex items-start gap-3 rounded-[10px] border px-3.5 py-3 text-[13.5px]', T[tone] || T.blue]">
    <Icon :name="ic" class="mt-px" />
    <div class="min-w-0 flex-1">
      <div v-if="title" class="font-semibold">{{ title }}</div>
      <div v-if="$slots.default" :class="['text-ink-2', title && 'mt-0.5']"><slot /></div>
    </div>
    <div v-if="$slots.actions" class="ml-auto flex shrink-0 gap-2"><slot name="actions" /></div>
  </div>
</template>
