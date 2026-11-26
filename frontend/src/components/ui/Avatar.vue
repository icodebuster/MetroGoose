<script setup>
/**
 * Initials avatar, tinted from the name (or `color`, a hex).
 * <Avatar name="Alex Taylor" size="sm|md|lg|xl" square />   sizes: xs sm md (default) lg xl
 */
import { computed } from 'vue'
import { initials, } from '@/lib/format'
import { avatarColor } from '@/lib/tones'
const props = defineProps({ name: { type: String, required: true }, size: { type: String, default: 'md' }, square: Boolean, color: String })
const c = computed(() => props.color || avatarColor(props.name))
const SIZE = { xs: 'size-5 text-[9px]', sm: 'size-6 text-[10px]', md: 'size-8 text-xs', lg: 'size-12 text-base', xl: 'size-14 text-lg' }
// Light: the colour on a pale tint of itself. Dark: a lighter colour on a deeper tint of the surface, so every hue stays readable.
const TINT = '[color:var(--av)] [background-color:color-mix(in_srgb,var(--av)_13%,#fff)] [border-color:color-mix(in_srgb,var(--av)_22%,#fff)] dark:[color:color-mix(in_srgb,var(--av)_50%,#fff)] dark:[background-color:color-mix(in_srgb,var(--av)_24%,var(--color-surface))] dark:[border-color:color-mix(in_srgb,var(--av)_40%,var(--color-surface))]'
</script>
<template>
  <span :title="name" :style="{ '--av': c }"
    :class="['inline-grid shrink-0 place-items-center border font-semibold', TINT, SIZE[size] || SIZE.md,
      square ? (size === 'lg' ? 'rounded-xl' : size === 'xl' ? 'rounded-[14px]' : 'rounded-lg') : 'rounded-full']">{{ initials(name) }}</span>
</template>
