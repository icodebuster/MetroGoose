<script setup>
/** <StatusBadge text="Active" />  tone is derived from the word (see lib/tones.js) unless given. */
import { computed } from 'vue'
import Badge from './Badge.vue'
import { statusTone } from '@/lib/tones'
const props = defineProps({ text: { type: String, required: true }, tone: String, dot: { type: Boolean, default: true }, square: Boolean, size: String })
const t = computed(() => props.tone || statusTone(props.text))
</script>
<template><Badge :tone="t" :dot="dot" :square="square" :size="size">{{ text }}</Badge></template>
