<script setup>
/** crumbs: ['Companies', '/companies'] pairs or plain strings, e.g. [['Companies','/companies'], 'Northwind Services']
 *  Objects work too: { label, to } navigates, { label, click: () => ... } runs code (a folder path inside a panel). */
import Icon from './Icon.vue'
defineProps({ items: { type: Array, default: () => [] } })
const norm = (c) => (Array.isArray(c) ? { label: c[0], to: c[1] } : typeof c === 'string' ? { label: c } : c)
</script>
<template>
  <nav v-if="items.length" class="mb-3 flex flex-wrap items-center gap-1.5 text-[13px] text-ink-3">
    <template v-for="(c, i) in items.map(norm)" :key="i">
      <Icon v-if="i" name="chevron-right" class="!size-3.5 text-ink-4" />
      <RouterLink v-if="c.to && i < items.length - 1" :to="c.to" class="hover:text-ink">{{ c.label }}</RouterLink>
      <button v-else-if="c.click && i < items.length - 1" type="button" class="hover:text-ink" @click="c.click(c)">{{ c.label }}</button>
      <span v-else :class="i === items.length - 1 && 'font-medium text-ink-2'">{{ c.label }}</span>
    </template>
  </nav>
</template>
