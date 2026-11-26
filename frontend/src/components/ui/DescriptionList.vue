<script setup>
/** <DescriptionList :cols="2"><DescItem label="ABN">84 612 447 903</DescItem>...</DescriptionList> */
defineProps({ cols: { type: Number, default: 2 } })
</script>
<template><div class="grid gap-x-6 gap-y-[18px]" :style="{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }"><slot /></div></template>
