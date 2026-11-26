<script setup>
/** Row in a <KeyValueList>: label left, value right. */
defineProps({ label: String, value: [String, Number] })
</script>
<template>
  <div class="flex gap-3 py-2.5 text-[13.5px]">
    <div class="w-[44%] shrink-0 text-ink-3">{{ label }}</div>
    <div class="min-w-0 flex-1 text-right font-medium text-ink"><slot>{{ value == null || value === '' ? '-' : value }}</slot></div>
  </div>
</template>
