<script setup>
/** Inline link. `to` navigates, `href` opens a URL in a new tab, neither = a button (listen with @click).
 * <TextLink to="/companies/1">Northwind Services</TextLink>  Icons inside line up with the text. */
defineProps({ to: String, href: String })
const cls = 'font-medium text-brand-600 hover:underline [&_svg]:inline [&_svg]:size-3.5 [&_svg]:align-[-2px]'
</script>
<template>
  <RouterLink v-if="to" :to="to" :class="cls"><slot /></RouterLink>
  <a v-else-if="href" :href="href" :class="cls" target="_blank" rel="noopener"><slot /></a>
  <button v-else type="button" :class="[cls, 'inline text-left']"><slot /></button>
</template>
