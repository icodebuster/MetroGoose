<script setup>
import { useRoute } from 'vue-router'
const route = useRoute()
</script>
<template>
  <ErrorState code="404" title="This page does not exist" text="The address may be mistyped, or the page may have moved.">
    <Kbd>{{ route.fullPath }}</Kbd>
    <template #actions><Btn variant="primary" icon="home" to="/">Go to the overview</Btn></template>
  </ErrorState>
</template>
