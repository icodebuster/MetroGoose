<script setup>
/** <ProgressBar :value="64" tone="amber" size="sm" /> */
import { computed } from 'vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({ value: { type: Number, default: 0 }, tone: { type: String, default: 'teal' }, size: { type: String, default: 'md' } })
const w = computed(() => Math.max(0, Math.min(100, props.value)) + '%')
</script>
<template>
  <div :class="['w-full overflow-hidden rounded-full bg-surface-3', size === 'sm' ? 'h-1.5' : 'h-2']">
    <i :class="['block h-full rounded-full', toneOf(tone).bar]" :style="{ width: w }" />
  </div>
</template>
