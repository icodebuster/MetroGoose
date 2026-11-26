<script setup>
/** Search box for toolbars and panels. <SearchField v-model="q" placeholder="Search quotes..." wide />  At least 260px wide (320px with wide); override with class="!min-w-0". */
import Icon from './Icon.vue'
const model = defineModel({ type: String, default: '' })
defineProps({ placeholder: { type: String, default: 'Search...' }, wide: Boolean })
</script>
<template>
  <label :class="['flex h-9 items-center gap-2 rounded-lg border border-line-strong bg-surface px-3 text-ink-4 shadow-xs focus-within:border-brand-500 focus-within:focus-ring [&_svg]:size-4', wide ? 'min-w-[320px]' : 'min-w-[260px]']">
    <Icon name="search" />
    <input v-model="model" :placeholder="placeholder" class="min-w-0 flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-ink-4" />
  </label>
</template>
