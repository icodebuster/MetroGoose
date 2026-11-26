<script setup>
/** <TimelineItem icon="mail" tone="blue" meta="2h ago">Morgan <b>sent</b> the quote</TimelineItem> */
import Icon from './Icon.vue'
import { tone as toneOf } from '@/lib/tones'
defineProps({ icon: { type: String, default: 'activity' }, tone: String, meta: String })
</script>
<template>
  <div class="relative pb-5 last:pb-0">
    <span :class="['absolute -left-7 top-0 grid size-6 place-items-center rounded-full border-2 bg-surface [&_svg]:size-3', tone ? [toneOf(tone).text, toneOf(tone).border] : 'border-line text-ink-3']"><Icon :name="icon" /></span>
    <div class="text-[13.5px] leading-5 text-ink-2 [&_b]:font-semibold [&_b]:text-ink"><slot /></div>
    <div v-if="meta" class="mt-0.5 text-[12.5px] text-ink-4">{{ meta }}</div>
    <div v-if="$slots.body" class="mt-2"><slot name="body" /></div>
  </div>
</template>
