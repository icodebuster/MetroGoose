<script setup>
/** Row of view chips (built-in + saved) for a useTable() instance. <ViewChips :table="t" /> */
defineProps({ table: { type: Object, required: true } })
</script>
<template>
  <div class="flex flex-wrap items-center gap-2">
    <template v-for="v in table.views.value" :key="v.key">
      <Chip :active="table.view.value === v.key" :count="table.countFor(v.key)" :icon="v.saved ? 'bookmark' : undefined" @click="table.setView(v.key)">{{ v.label }}</Chip>
      <button v-if="v.saved && table.view.value === v.key" type="button" class="-ml-1 grid size-6 place-items-center rounded-full text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:size-3.5" title="Remove this saved view" @click="table.deleteView(v.key)"><Icon name="x" /></button>
    </template>
    <Chip icon="plus" dashed @click="table.saveView()">Add view</Chip>
  </div>
</template>
