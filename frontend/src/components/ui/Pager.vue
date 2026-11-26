<script setup>
/** <Pager :table="t" /> (wired) or <Pager :from="1" :to="25" :total="82" @prev="..." @next="..." /> (static)
 *  Static pagers emit prev / next and disable the buttons at either end. */
import { computed } from 'vue'
import Btn from './Btn.vue'
const props = defineProps({ from: { type: Number, default: 1 }, to: Number, total: [Number, String], table: Object })
const emit = defineEmits(['prev', 'next'])
const t = props.table
const f = computed(() => (t ? (t.total.value ? (t.page.value - 1) * t.pageSize + 1 : 0) : props.from))
const tt = computed(() => (t ? Math.min(t.page.value * t.pageSize, t.total.value) : props.to))
const tot = computed(() => (t ? t.total.value : props.total))
const atStart = computed(() => (t ? t.page.value <= 1 : f.value <= 1))
const atEnd = computed(() => (t ? t.page.value >= t.pages.value : tt.value != null && tt.value >= Number(tot.value)))
const prev = () => { if (!t) emit('prev'); else if (t.page.value > 1) t.page.value-- }
const next = () => { if (!t) emit('next'); else if (t.page.value < t.pages.value) t.page.value++ }
</script>
<template>
  <div class="flex w-full items-center gap-2">
    <span>Showing <b class="font-semibold text-ink">{{ f }}-{{ tt }}</b> of {{ tot }}</span>
    <span class="flex-1" />
    <Btn size="sm" icon="chevron-left" title="Previous" :disabled="atStart" @click="prev" />
    <Btn size="sm" icon="chevron-right" title="Next" :disabled="atEnd" @click="next" />
  </div>
</template>
