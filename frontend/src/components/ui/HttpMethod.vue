<script setup>
/** API method pill. <HttpMethod method="GET" />  GET blue, POST green, PUT/PATCH amber, DELETE red, anything else gray. */
defineProps({ method: { type: String, required: true } })
const M = {
  GET: 'bg-blue-50 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300', POST: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  PATCH: 'bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300', PUT: 'bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300', DELETE: 'bg-red-50 text-red-700 dark:bg-red-500/15 dark:text-red-300',
}
</script>
<template><span :class="['rounded-[5px] px-1.5 py-1 font-mono text-[11px] font-bold leading-none tracking-[0.02em]', M[method.toUpperCase()] || 'bg-surface-3 text-ink-2']">{{ method.toUpperCase() }}</span></template>
