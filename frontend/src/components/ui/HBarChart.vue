<script setup>
/** Horizontal bars. data: [{ label, value, display?, tone? }] */
import { computed } from 'vue'
import ProgressBar from './ProgressBar.vue'
const props = defineProps({ data: { type: Array, required: true }, max: Number, labelWidth: { type: Number, default: 160 }, valueWidth: { type: Number, default: 96 } })
const m = computed(() => props.max || Math.max(...props.data.map((d) => d.value), 1))
</script>
<template>
  <div class="flex flex-col gap-3">
    <div v-for="d in data" :key="d.label" class="grid items-center gap-3 text-[13px]" :style="{ gridTemplateColumns: `${labelWidth}px 1fr ${valueWidth}px` }">
      <span class="truncate font-medium text-ink-2">{{ d.label }}</span>
      <ProgressBar :value="(d.value / m) * 100" :tone="d.tone || 'teal'" />
      <span class="num text-right font-semibold">{{ d.display ?? d.value }}</span>
    </div>
  </div>
</template>
