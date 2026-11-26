<script setup>
/**
 * Filter / view chip. <Chip active :count="847">All pipeline</Chip>  <Chip icon="plus" dashed>Add view</Chip>
 * A button (listen with @click) or a link with `to`. removable adds an x: the whole chip is the click target, so remove it in @click.
 */
import Icon from './Icon.vue'
defineProps({ active: Boolean, icon: String, count: [Number, String], dashed: Boolean, removable: Boolean, to: String })
</script>
<template>
  <component :is="to ? 'RouterLink' : 'button'" :to="to" type="button" :aria-pressed="active || undefined"
    :class="['inline-flex h-7 items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 text-[13px] font-medium transition-colors [&_svg]:size-3.5',
      active ? 'border-brand-100 bg-brand-50 text-brand-700' : 'border-line bg-surface text-ink-2 hover:border-line-strong',
      dashed && 'border-dashed !text-ink-3']">
    <Icon v-if="icon" :name="icon" /><slot />
    <span v-if="count != null" :class="['font-semibold', active ? 'text-brand-600/70' : 'text-ink-4']">{{ count }}</span>
    <Icon v-if="removable" name="x" class="text-ink-4" />
  </component>
</template>
