<script setup>
import { computed } from 'vue'
import { ICONS } from '@/lib/icons'
const props = defineProps({ name: { type: String, required: true } })
const paths = computed(() => ICONS[props.name] || ICONS.help)
</script>
<template>
  <svg class="size-[18px] shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" v-html="paths" />
</template>
