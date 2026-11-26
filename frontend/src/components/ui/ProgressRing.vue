<script setup>
/** <ProgressRing :value="42" label="42%" size="md|sm|lg" /> */
const props = defineProps({ value: { type: Number, default: 0 }, label: String, size: { type: String, default: 'md' }, color: { type: String, default: 'var(--color-brand-500)' } })
const S = { sm: [24, 18, '8px'], md: [40, 30, '10.5px'], lg: [96, 78, '20px'] }
</script>
<template>
  <span class="inline-grid shrink-0 place-items-center rounded-full"
    :style="{ width: S[size][0] + 'px', height: S[size][0] + 'px', background: `conic-gradient(${color} ${value}%, var(--color-surface-3) 0)` }">
    <span class="grid place-items-center rounded-full bg-surface font-semibold" :style="{ width: S[size][1] + 'px', height: S[size][1] + 'px', fontSize: S[size][2] }">{{ size === 'sm' ? '' : (label ?? value + '%') }}</span>
  </span>
</template>
