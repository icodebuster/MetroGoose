<script setup>
/** Vertical bars. data: [{ label, value, value2?, title? }]. <BarChart :data="d" :height="200" legend="Won,Lost" /> */
import { computed } from 'vue'
const props = defineProps({ data: { type: Array, required: true }, height: { type: Number, default: 200 }, max: Number, format: Function })
const m = computed(() => props.max || Math.max(...props.data.map((d) => Math.max(d.value, d.value2 || 0)), 1))
</script>
<template>
  <div class="flex items-end gap-2.5 pt-2" :style="{ height: height + 'px' }">
    <div v-for="d in data" :key="d.label" class="flex h-full flex-1 flex-col items-center justify-end gap-1.5">
      <div class="flex h-full w-full items-end justify-center gap-1">
        <i class="block w-full max-w-10 rounded-t-md rounded-b-sm bg-brand-500" :style="{ height: (d.value / m) * 100 + '%' }" :title="d.title || (format ? format(d.value) : d.value)" />
        <i v-if="d.value2 != null" class="block w-full max-w-10 rounded-t-md rounded-b-sm bg-brand-200" :style="{ height: (d.value2 / m) * 100 + '%' }" />
      </div>
      <span class="text-[11.5px] text-ink-3">{{ d.label }}</span>
    </div>
  </div>
</template>
