<script setup>
/** Radio dot (display only). Put it in a button or label that sets the value: <Radio :checked="plan === 'monthly'" />  For a set of choices use <RadioCards>. */
defineProps({ checked: Boolean })
</script>
<template>
  <span :class="['inline-grid size-4 shrink-0 place-items-center rounded-full border-[1.5px] bg-surface', checked ? 'border-brand-500' : 'border-line-strong']">
    <i v-if="checked" class="size-2 rounded-full bg-brand-500" />
  </span>
</template>
