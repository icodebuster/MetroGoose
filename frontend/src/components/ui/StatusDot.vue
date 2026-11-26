<script setup>
/**
 * Small coloured dot for a state: live, syncing, online, overdue, a category in a dense row.
 * <StatusDot tone="green">Connected</StatusDot>   <StatusDot tone="blue" pulse>Syncing</StatusDot>   <StatusDot tone="red" title="Overdue" />
 * tone: teal (default) | green | amber | red | blue | violet | orange | gray (lib/tones). size: sm (6px) | md (8px, default) | lg (10px).
 * pulse: a ring that pings outward, for things happening right now. It is switched off when the user prefers reduced motion.
 * Default slot: the label beside the dot. Colour never carries the meaning alone: without a label, pass `title`
 * so hover and screen readers get the meaning.
 */
import { tone as toneOf } from '@/lib/tones'
defineProps({ tone: { type: String, default: 'teal' }, size: { type: String, default: 'md' }, pulse: Boolean, title: String })
const SIZE = { sm: 'size-1.5', md: 'size-2', lg: 'size-2.5' }
</script>
<template>
  <span :class="['inline-flex max-w-full items-center align-middle', $slots.default && 'gap-2 text-[13px] text-ink-2']" :title="title"
    :role="title && !$slots.default ? 'img' : undefined" :aria-label="title && !$slots.default ? title : undefined">
    <span :class="['relative inline-flex shrink-0', SIZE[size] || SIZE.md]" aria-hidden="true">
      <i v-if="pulse" :class="['absolute inline-flex size-full animate-ping rounded-full opacity-60 motion-reduce:hidden', toneOf(tone).dot]" />
      <i :class="['relative inline-block size-full rounded-full', toneOf(tone).dot]" />
    </span>
    <slot />
  </span>
</template>
