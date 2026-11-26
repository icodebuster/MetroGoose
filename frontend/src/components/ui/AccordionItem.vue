<script setup>
/**
 * One section of an <Accordion>.
 * <AccordionItem value="freight" title="Freight and logistics" sub="2 deliveries booked" icon="truck">
 *   <template #right><Badge tone="amber">Due Fri</Badge></template>
 *   Panel content...
 * </AccordionItem>
 * value: identifies the item in the Accordion's v-model (defaults to a generated id). disabled: header cannot be opened.
 * Slots: default (panel), #title (rich header text), #right (badges or counts before the chevron; keep them non-interactive).
 */
import { computed, inject, useId } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ value: [String, Number], title: String, sub: String, icon: String, disabled: Boolean })
const acc = inject('accordion', null)
const uid = useId()
const key = computed(() => props.value ?? uid)
const open = computed(() => !!acc?.isOpen(key.value))
const variant = computed(() => acc?.variant() || 'bordered')
const headId = 'acc-h-' + uid, panelId = 'acc-p-' + uid
const toggle = () => { if (!props.disabled) acc?.toggle(key.value) }
const PAD = { bordered: 'px-4', flush: 'px-5', separated: 'px-4' }
// With an icon the panel text lines up with the title (padding + 32px icon + 12px gap).
const INDENT = { bordered: 'sm:pl-[60px]', flush: 'sm:pl-[64px]', separated: 'sm:pl-[60px]' }
</script>
<template>
  <div :class="variant === 'separated' && 'overflow-hidden rounded-xl border border-line bg-surface shadow-xs'">
    <h3 class="m-0">
      <button :id="headId" data-acc-head type="button" :aria-expanded="open" :aria-controls="panelId" :disabled="disabled" @click="toggle"
        :class="['group flex w-full items-center gap-3 py-3 text-left transition-colors outline-none focus-visible:shadow-[inset_0_0_0_3px_var(--focus)]', PAD[variant] || PAD.bordered,
          disabled ? 'cursor-not-allowed opacity-50' : 'hover:bg-surface-2 dark:hover:bg-surface-3']">
        <span v-if="icon" class="grid size-8 shrink-0 place-items-center rounded-lg bg-surface-3 text-ink-2 [&_svg]:size-4"><Icon :name="icon" /></span>
        <span class="min-w-0 flex-1">
          <span class="block text-[13.5px] font-semibold leading-5 text-ink"><slot name="title">{{ title }}</slot></span>
          <span v-if="sub" class="block truncate text-[12.5px] leading-[18px] text-ink-3">{{ sub }}</span>
        </span>
        <span v-if="$slots.right" class="flex shrink-0 items-center gap-2 text-[12.5px] text-ink-3"><slot name="right" /></span>
        <Icon name="chevron-down" :class="['!size-4 text-ink-4 transition-transform duration-200 motion-reduce:transition-none', open && 'rotate-180 text-ink-2']" />
      </button>
    </h3>
    <!-- Grid rows animate the height without measuring; inert keeps a closed panel out of the tab order. -->
    <div :id="panelId" role="region" :aria-labelledby="headId" :inert="!open"
      :class="['grid transition-[grid-template-rows] duration-200 ease-out motion-reduce:transition-none', open ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]']">
      <div class="min-h-0 overflow-hidden">
        <div :class="['pb-4 pt-0.5 text-[13.5px] leading-[21px] text-ink-2', PAD[variant] || PAD.bordered, icon && INDENT[variant]]"><slot /></div>
      </div>
    </div>
  </div>
</template>
