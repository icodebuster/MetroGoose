<script setup>
/**
 * Ranked names with a bar each, where every row can be opened. (The kit's HBarChart is the same picture without the click.)
 * <RankList :rows="rows" :format="moneyWhole" @select="(row) => ..." />
 * rows: [{ key, label, sublabel?, value }], largest first. Bars are drawn against the largest value.
 */
import { computed } from 'vue'
const props = defineProps({ rows: { type: Array, required: true }, format: Function, tone: { type: String, default: 'teal' } })
const emit = defineEmits(['select'])
const max = computed(() => Math.max(...props.rows.map((r) => r.value), 0) || 1)
const fmt = (v) => (props.format ? props.format(v) : Number(v).toLocaleString('en-AU'))
</script>
<template>
  <ul class="flex flex-col gap-1">
    <li v-for="r in rows" :key="r.key">
      <button type="button" class="group -mx-2 block w-[calc(100%+16px)] rounded-lg px-2 py-2 text-left outline-none hover:bg-surface-2 focus-visible:focus-ring dark:hover:bg-surface-3" @click="emit('select', r)">
        <span class="flex items-baseline justify-between gap-3 text-[13.5px]">
          <span class="min-w-0 truncate font-medium text-ink-2 group-hover:text-ink">{{ r.label }}</span>
          <span class="num shrink-0 font-semibold text-ink">{{ fmt(r.value) }}</span>
        </span>
        <ProgressBar class="mt-1.5" size="sm" :value="(r.value / max) * 100" :tone="tone" />
        <span v-if="r.sublabel" class="mt-1 block truncate text-[12.5px] text-ink-3">{{ r.sublabel }}</span>
      </button>
    </li>
  </ul>
</template>
