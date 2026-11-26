<script setup>
/** <DivisionBadge text="Expo" />  square badge for divisions / types */
import { computed } from 'vue'
import Badge from './Badge.vue'
import { statusTone } from '@/lib/tones'
const props = defineProps({ text: { type: String, required: true }, tone: String })
const t = computed(() => props.tone || statusTone(props.text))
</script>
<template><Badge :tone="t" square>{{ text }}</Badge></template>
