<script setup>
/**
 * Sign-off lines at the foot of a printed sheet, with the document's foot line under them.
 * <DocSignOff :labels="['Packed by', 'Checked by', 'Date']" foot="Acme Pty Ltd" />
 * labels: one line to sign per label. Three share the width; a fourth or fifth makes more columns.
 * foot: text at the left of the foot line, with the page number at the right ("Page 1 of 1"; set page and pages on a longer document).
 *   :foot="false" leaves the foot line out, for a sheet whose PrintPaper already prints one on every page.
 */
import { computed } from 'vue'
const props = defineProps({ labels: { type: Array, required: true }, foot: { type: [String, Boolean], default: '' }, page: { type: Number, default: 1 }, pages: { type: Number, default: 1 } })
const cols = computed(() => Math.max(3, props.labels.length))
</script>
<template>
  <div>
    <div v-if="labels.length" class="mt-11 grid gap-7" :style="{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }">
      <div v-for="l in labels" :key="l" class="border-t border-ink-2 pt-1.5 text-[11.5px] text-ink-3">{{ l }}</div>
    </div>
    <div v-if="foot !== false" class="mt-7 flex justify-between gap-4 text-[11px] text-ink-4"><span class="min-w-0">{{ foot === true ? '' : foot }}</span><span class="shrink-0 whitespace-nowrap">Page {{ page }} of {{ pages }}</span></div>
  </div>
</template>
