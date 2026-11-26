<script setup>
/**
 * Joins buttons into one control: shared borders, rounded only at the ends.
 * <BtnGroup><Btn icon="chevron-left" title="Previous" /><Btn>Today</Btn><Btn icon="chevron-right" title="Next" /></BtnGroup>
 * A focused button is lifted so its focus ring is not hidden under its neighbour.
 */
</script>
<template>
  <div class="inline-flex [&>*]:relative [&>*]:rounded-none [&>*]:-ml-px [&>*:first-child]:ml-0 [&>*:first-child]:rounded-l-lg [&>*:last-child]:rounded-r-lg [&>*:focus-visible]:z-[1]"><slot /></div>
</template>
