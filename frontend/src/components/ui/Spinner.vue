<script setup>
/**
 * Loading indicator. <Spinner />  <Spinner size="sm" tone="current" label="Syncing with Xero" />
 * size: xs (12px) | sm (16px) | md (20px, default) | lg (32px)
 * tone: brand (default) | current (inherits the text colour, for buttons and inline text) | white (on dark or brand fills)
 * label: visible text beside it; without one the spinner still announces "Loading" to screen readers.
 * block: centred in its container with the label underneath, for panel and page loading states.
 */
defineProps({
  size: { type: String, default: 'md' },
  tone: { type: String, default: 'brand' },
  label: String,
  block: Boolean,
})
const SIZE = { xs: 'size-3', sm: 'size-4', md: 'size-5', lg: 'size-8' }
const TONE = { brand: 'text-brand-500', current: 'text-current', white: 'text-white' }
const LABEL = { xs: 'text-[12px]', sm: 'text-[12.5px]', md: 'text-[13px]', lg: 'text-[13.5px]' }
const LABEL_TONE = { brand: 'text-ink-3', current: 'text-current', white: 'text-white' }
</script>
<template>
  <span role="status" aria-live="polite" :class="[block ? 'flex w-full flex-col items-center justify-center gap-3 py-8 text-center' : 'inline-flex items-center gap-2 align-middle']">
    <svg :class="['shrink-0 animate-spin', SIZE[size] || SIZE.md, TONE[tone] || TONE.brand]" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="2.5" class="opacity-20" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" />
    </svg>
    <span v-if="label || $slots.default" :class="['font-medium', LABEL[size] || LABEL.md, LABEL_TONE[tone] || LABEL_TONE.brand]"><slot>{{ label }}</slot></span>
    <span v-else class="sr-only">Loading</span>
  </span>
</template>
