<script setup>
/** A label/value pair. Empty value (no slot, no value prop) shows "Not set". span: number or 'all'. */
defineProps({ label: String, value: [String, Number], span: [Number, String] })
</script>
<template>
  <div :style="span && { gridColumn: span === 'all' ? '1 / -1' : `span ${span}` }" class="min-w-0">
    <div class="mb-1 text-[12.5px] font-medium text-ink-3">{{ label }}</div>
    <div v-if="$slots.default" class="break-words text-sm font-medium text-ink"><slot /></div>
    <div v-else-if="value != null && value !== ''" class="break-words text-sm font-medium text-ink">{{ value }}</div>
    <div v-else class="text-sm text-ink-4">Not set</div>
  </div>
</template>
