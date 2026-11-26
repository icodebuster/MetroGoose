<script setup>
/**
 * Standalone page selector (for lists not built on useTable; tables use <Pager :table>).
 * <Pagination v-model:page="page" :total="386" :page-size="20" summary :page-sizes="[10, 20, 50]" />
 * v-model:page: 1-based page. v-model:page-size: rows per page (a plain :page-size works too).
 * siblings: pages shown each side of the current one (default 1). The first and last page always show; gaps become an ellipsis,
 * and the number of buttons stays the same as you move, so nothing jumps under the pointer.
 * summary: "Showing 21-40 of 386". page-sizes: adds a rows-per-page select. first-last: adds jump-to-first and last buttons.
 * compact: "Page 2 of 20" with previous / next only. It also switches to that by itself when its container is under 448px wide.
 */
import { computed, watch } from 'vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
const props = defineProps({
  total: { type: Number, required: true },
  siblings: { type: Number, default: 1 },
  pageSizes: Array,
  summary: Boolean,
  firstLast: Boolean,
  compact: Boolean,
  noun: { type: String, default: '' },
})
const page = defineModel('page', { type: Number, default: 1 })
const pageSize = defineModel('pageSize', { type: Number, default: 20 })
const pages = computed(() => Math.max(1, Math.ceil(props.total / Math.max(1, pageSize.value))))
const cur = computed(() => Math.min(Math.max(1, page.value || 1), pages.value))
watch(pages, (n) => { if (page.value > n) page.value = n })
const from = computed(() => (props.total ? (cur.value - 1) * pageSize.value + 1 : 0))
const to = computed(() => Math.min(cur.value * pageSize.value, props.total))

const range = (a, b) => Array.from({ length: Math.max(0, b - a + 1) }, (_, i) => a + i)
/** 1 … 4 5 6 … 20 with a fixed length of 2 * siblings + 5 once there are more pages than that. */
const items = computed(() => {
  const n = pages.value, p = cur.value, s = Math.max(0, props.siblings)
  if (n <= 2 * s + 5) return range(1, n)
  const start = Math.max(Math.min(p - s, n - 2 * s - 2), 3)
  const end = Math.min(Math.max(p + s, 2 * s + 3), n - 2)
  return [1, start > 3 ? 'gap-start' : 2, ...range(start, end), end < n - 2 ? 'gap-end' : n - 1, n]
})
const go = (p) => { page.value = Math.min(Math.max(1, p), pages.value) }
// Changing the page size keeps the first row of the current page in view.
function setSize(v) {
  const size = Number(v)
  const first = (cur.value - 1) * pageSize.value
  pageSize.value = size
  page.value = Math.floor(first / size) + 1
}
const fmt = (n) => n.toLocaleString('en-AU')
const NAV = 'grid size-8 shrink-0 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:pointer-events-none disabled:opacity-40 [&_svg]:size-4'
</script>
<template>
  <div class="@container w-full min-w-0">
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-[13px] text-ink-3">
      <span v-if="summary" class="num mr-auto">
        <template v-if="total">Showing <b class="font-semibold text-ink">{{ fmt(from) }}-{{ fmt(to) }}</b> of {{ fmt(total) }}{{ noun ? ' ' + noun : '' }}</template>
        <template v-else>No {{ noun || 'results' }}</template>
      </span>
      <span v-if="pageSizes?.length" class="flex items-center gap-2 whitespace-nowrap">
        <span aria-hidden="true">Rows per page</span>
        <SelectMenu :model-value="pageSize" :options="pageSizes" aria-label="Rows per page" data-page-size class="num" @change="setSize" />
      </span>
      <nav aria-label="Pagination" class="flex items-center gap-1">
        <button v-if="firstLast" type="button" :class="NAV" :disabled="cur <= 1" aria-label="First page" @click="go(1)"><Icon name="chevrons-left" /></button>
        <button type="button" :class="NAV" :disabled="cur <= 1" aria-label="Previous page" @click="go(cur - 1)"><Icon name="chevron-left" /></button>
        <!-- Full list from 448px of container width; "Page 2 of 20" below that or when compact. -->
        <span v-if="!compact" class="hidden items-center gap-1 @md:flex">
          <template v-for="it in items" :key="it">
            <span v-if="typeof it === 'string'" class="grid h-8 w-6 place-items-center text-ink-4" aria-hidden="true">…</span>
            <button v-else type="button" :aria-label="`Page ${it}`" :aria-current="it === cur ? 'page' : undefined" @click="go(it)"
              :class="['num h-8 min-w-8 rounded-lg px-2 text-[13px] focus-visible:focus-ring', it === cur ? 'bg-brand-50 font-semibold text-brand-700 ring-1 ring-inset ring-brand-200' : 'font-medium text-ink-2 hover:bg-surface-3 hover:text-ink']">{{ fmt(it) }}</button>
          </template>
        </span>
        <span :class="['num whitespace-nowrap px-2 text-[13px] text-ink-3', !compact && '@md:hidden']" aria-live="polite">Page <b class="font-semibold text-ink">{{ fmt(cur) }}</b> of {{ fmt(pages) }}</span>
        <button type="button" :class="NAV" :disabled="cur >= pages" aria-label="Next page" @click="go(cur + 1)"><Icon name="chevron-right" /></button>
        <button v-if="firstLast" type="button" :class="NAV" :disabled="cur >= pages" aria-label="Last page" @click="go(pages)"><Icon name="chevrons-right" /></button>
      </nav>
    </div>
  </div>
</template>
