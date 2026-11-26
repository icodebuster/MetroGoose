<script setup>
/**
 * The key facts grid under the header of a printed document: project, client, due date, who is responsible.
 * <DocMeta :items="[['Project', '1001 Spring launch'], ['Client', 'Acme Motors'], ['Due', '12 Mar 2026']]" />
 * items: [[label, value]] or [{ label, value }]. A missing value prints as a dash, so a blank is never mistaken for "none".
 * cols: columns across the sheet (default 4). Eight facts in four columns make two tidy rows; use 3 for long values.
 * Slot #value="{ item, label, value }" replaces how a value is drawn (a tick box, a mono code).
 */
import { computed } from 'vue'
const props = defineProps({ items: { type: Array, required: true }, cols: { type: Number, default: 4 } })
const list = computed(() => props.items.map((it) => (Array.isArray(it) ? { label: it[0], value: it[1], item: it } : { label: it?.label, value: it?.value, item: it })))
</script>
<template>
  <dl class="mb-6 grid gap-x-5 gap-y-3.5" :style="{ gridTemplateColumns: `repeat(${Math.max(1, cols)}, minmax(0, 1fr))` }">
    <div v-for="(f, i) in list" :key="`${i}:${f.label}`" class="min-w-0">
      <dt class="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-ink-3">{{ f.label }}</dt>
      <dd class="mt-0.5 break-words text-[13px] font-semibold text-ink"><slot name="value" :item="f.item" :label="f.label" :value="f.value">{{ f.value == null || f.value === '' ? '-' : f.value }}</slot></dd>
    </div>
  </dl>
</template>
