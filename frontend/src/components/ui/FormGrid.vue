<script setup>
/** Columns of fields inside a FormSection. <FormGrid :cols="3"><Field label="Suburb">...</Field></FormGrid>  A Field with span="all" (or :span="2") takes more columns.
 * On a phone (under 640px) the fields stack in one column. */
defineProps({ cols: { type: Number, default: 2 } })
</script>
<template><div class="grid gap-x-5 gap-y-4 max-sm:!grid-cols-1 max-sm:[&>*]:!col-span-1" :style="{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }"><slot /></div></template>
