<script setup>
/** Table toolbar row. Bind the search box with v-model:q="t.q.value". <Toolbar search="Search companies..."> chips... <template #right>buttons</template></Toolbar> */
import SearchField from './SearchField.vue'
defineProps({ search: String })
const q = defineModel('q', { type: String, default: '' })
</script>
<template>
  <div class="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3">
    <slot name="left" />
    <SearchField v-if="search" v-model="q" :placeholder="search" />
    <slot />
    <span class="flex-1" />
    <div v-if="$slots.right" class="flex items-center gap-2 max-sm:flex-wrap"><slot name="right" /></div>
  </div>
</template>
