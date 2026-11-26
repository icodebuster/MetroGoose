<script setup>
/**
 * Button that copies a value and confirms it: the icon flips to a green check for a moment.
 * <CopyButton value="Q20057.01_01" title="Copy quote number" />   <CopyButton :value="link" label="Copy link" variant="secondary" />
 * value: the text to copy, or a function that returns it (for text built at the moment of the click).
 * label: visible text; without it the button is icon-only and `title` names it. copied-label: text while confirmed (default "Copied").
 * toast: a message to show as well (default none: the check is the feedback). size: sm (default) | md | lg.
 * variant: ghost (default) | secondary | primary | soft. Emits `copied` with the text. A blocked clipboard shows an error toast.
 */
import Btn from './Btn.vue'
import { useCopy } from './useCopy'
const props = defineProps({
  value: { type: [String, Number, Function], default: '' }, label: String, copiedLabel: { type: String, default: 'Copied' },
  title: { type: String, default: 'Copy' }, toast: String, size: { type: String, default: 'sm' }, variant: { type: String, default: 'ghost' }, disabled: Boolean,
})
const emit = defineEmits(['copied'])
const { copied, copy } = useCopy()
async function run() {
  const text = String(typeof props.value === 'function' ? props.value() : props.value ?? '')
  if (await copy(text, props.toast)) emit('copied', text)
}
</script>
<template>
  <span class="relative inline-flex shrink-0 align-middle">
    <Btn v-if="label" :variant="variant" :size="size" :icon="copied ? 'check' : 'copy'" :disabled="disabled"
      :class="copied && variant !== 'primary' && '!text-emerald-700 dark:!text-emerald-300'" @click.stop="run">{{ copied ? copiedLabel : label }}</Btn>
    <Btn v-else :variant="variant" :size="size" :icon="copied ? 'check' : 'copy'" :title="copied ? copiedLabel : title" :disabled="disabled"
      :class="copied && variant !== 'primary' && '!text-emerald-700 dark:!text-emerald-300'" @click.stop="run" />
    <!-- The wrapper is relative so this status stays inside a scrolling table instead of widening the page. -->
    <span class="sr-only" role="status">{{ copied ? copiedLabel : '' }}</span>
  </span>
</template>
