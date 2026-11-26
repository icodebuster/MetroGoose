<script setup>
/** Two-column form section: title + description on the left, fields on the right. Stacks inside modals. */
import { inject } from 'vue'
defineProps({ title: String, desc: String })
const inOverlay = inject('inOverlay', false)
</script>
<template>
  <div :class="['grid border-t border-line first:border-t-0 first:pt-0', inOverlay ? 'grid-cols-1 gap-3 py-5' : 'grid-cols-[280px_minmax(0,880px)] gap-8 py-7 max-lg:grid-cols-1 max-lg:gap-4']">
    <div>
      <h3 class="text-[15px] font-semibold leading-[22px] text-ink">{{ title }}</h3>
      <p v-if="desc || $slots.desc" class="mt-1 text-[13px] leading-[19px] text-ink-3"><slot name="desc">{{ desc }}</slot></p>
    </div>
    <div class="flex min-w-0 flex-col gap-4"><slot /></div>
  </div>
</template>
