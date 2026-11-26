<script setup>
defineProps({ title: String, count: [Number, String] })
</script>
<template>
  <div class="mb-3 mt-2 flex items-center gap-2.5">
    <h2 class="text-base font-semibold">{{ title }}</h2><span v-if="count != null" class="font-semibold text-ink-4">{{ count }}</span>
    <span class="flex-1" /><slot />
  </div>
</template>
