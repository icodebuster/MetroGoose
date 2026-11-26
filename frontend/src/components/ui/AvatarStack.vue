<script setup>
/**
 * Overlapping avatars for a team. <AvatarStack :names="['Morgan Lee', 'Sam Patel', 'Ava Chen']" :max="3" />
 * Shows up to `max` avatars, then a "+N" bubble whose tooltip lists the rest.
 */
import Avatar from './Avatar.vue'
defineProps({ names: { type: Array, required: true }, size: { type: String, default: 'sm' }, max: { type: Number, default: 5 } })
const MORE = { xs: 'size-5 text-[9px]', sm: 'size-6 text-[10px]', md: 'size-8 text-xs', lg: 'size-12 text-sm', xl: 'size-14 text-base' }
</script>
<template>
  <span class="inline-flex">
    <Avatar v-for="(n, i) in names.slice(0, max)" :key="n" :name="n" :size="size" :class="['ring-2 ring-surface', i && '-ml-1.5']" />
    <span v-if="names.length > max" :title="names.slice(max).join(', ')" :class="['-ml-1.5 inline-grid place-items-center rounded-full bg-surface-3 font-semibold text-ink-3 ring-2 ring-surface', MORE[size] || MORE.sm]">+{{ names.length - max }}</span>
  </span>
</template>
