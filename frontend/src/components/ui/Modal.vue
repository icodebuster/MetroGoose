<script setup>
/**
 * Dialog panel (render inside <Overlay>). size: sm | md | lg | xl.
 * Emits `close` from the X button when there is no close-to.
 * <Modal title="New address" sub="..." icon="map-pin" tone="red" close-to="/companies/1"> body <template #footer>...</template></Modal>
 * tone (icon tile): brand (default) | red | amber | violet | blue. On phones the panel takes the full width less a small gutter.
 */
import { provide, reactive } from 'vue'
import RequiredNote from './RequiredNote.vue'
import Icon from './Icon.vue'
import Btn from './Btn.vue'
defineProps({ title: String, sub: String, icon: String, tone: String, size: { type: String, default: 'md' }, closeTo: String, drawer: Boolean })
const emit = defineEmits(['close'])
function close() { emit('close') }
provide('inOverlay', true)
const formMeta = reactive({ required: 0 })
provide('formMeta', formMeta)
const W = { sm: 'max-w-[440px]', md: 'max-w-[560px]', lg: 'max-w-[760px]', xl: 'max-w-[1040px]' }
const IC = {
  red: 'border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/15 dark:text-red-300',
  amber: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-500/30 dark:bg-amber-500/15 dark:text-amber-300',
  violet: 'border-violet-200 bg-violet-50 text-violet-700 dark:border-violet-500/30 dark:bg-violet-500/15 dark:text-violet-300',
  blue: 'border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/15 dark:text-blue-300',
}
</script>
<template>
  <div :class="['flex flex-col bg-surface shadow-xl dark:ring-1 dark:ring-line', drawer ? ['h-[var(--vh)] max-w-full', size === 'lg' ? 'w-[720px]' : size === 'xl' ? 'w-[900px]' : 'w-[520px]'] : ['max-h-[calc(var(--vh)-96px)] w-full rounded-2xl', W[size] || W.md]]">
    <div class="flex items-start gap-3.5 px-6 pt-5 max-sm:px-4">
      <div v-if="icon" :class="['grid size-11 shrink-0 place-items-center rounded-xl border [&_svg]:size-5', IC[tone] || 'border-brand-100 bg-brand-50 text-brand-600']"><Icon :name="icon" /></div>
      <div class="min-w-0 flex-1">
        <h2 class="text-lg font-semibold leading-[26px] tracking-[-0.01em]"><slot name="title">{{ title }}</slot></h2>
        <p v-if="sub || $slots.sub" class="mt-1 text-[13.5px] text-ink-3"><slot name="sub">{{ sub }}</slot></p>
        <RequiredNote v-if="formMeta.required" class="mt-1" />
      </div>
      <slot name="header-actions" />
      <Btn variant="ghost" icon="x" title="Close" :to="closeTo" @click="!closeTo && close()" />
    </div>
    <div :class="['overflow-y-auto px-6 py-5 max-sm:px-4', drawer && 'flex-1']"><slot /></div>
    <div v-if="$slots.footer" class="flex items-center justify-end gap-2 border-t border-line px-6 py-4 max-sm:flex-wrap max-sm:px-4"><slot name="footer" /></div>
  </div>
</template>
