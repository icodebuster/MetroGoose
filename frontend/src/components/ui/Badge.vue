<script setup>
/** <Badge tone="green" dot>Active</Badge>  tones: gray green amber red blue violet teal orange */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({ tone: { type: String, default: 'gray' }, dot: Boolean, square: Boolean, size: { type: String, default: 'md' }, icon: String, outline: Boolean })
const t = computed(() => toneOf(props.tone))
</script>
<template>
  <span :class="['inline-flex items-center gap-[5px] whitespace-nowrap font-semibold ring-1 ring-inset', t.badge, outline && '!bg-surface',
    square ? 'rounded-md' : 'rounded-full', size === 'lg' ? 'h-[26px] px-2.5 text-[12.5px]' : 'h-[22px] px-2 text-xs']">
    <i v-if="dot" :class="['size-1.5 rounded-full', t.dot]" />
    <Icon v-if="icon" :name="icon" class="!size-3" />
    <slot />
  </span>
</template>
