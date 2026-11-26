<script setup>
/** Marks a page that is a proposal (the current page errors or redirects). */
import Icon from './Icon.vue'
</script>
<template>
  <span class="inline-flex items-center gap-1.5 rounded-full border border-violet-200 bg-violet-50 px-2.5 py-0.5 text-xs font-semibold text-violet-700 dark:border-violet-500/30 dark:bg-violet-500/15 dark:text-violet-300 [&_svg]:size-3.5">
    <Icon name="sparkles" /><slot>Proposed page</slot>
  </span>
</template>
