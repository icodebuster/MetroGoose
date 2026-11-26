<script setup>
/**
 * The frame every chart card shares: a title, a row of filters, the chart, the same numbers as a table, CSV export, and the loading, empty and error states.
 * <ChartCard title="Won by month" sub="Ex GST" icon="bar-chart" :columns="cols" :rows="rows" export-name="won-by-month" :loading="busy">
 *   <template #filters><Segmented v-model="division" :items="['All', 'Expo', 'M & E']" size="sm" /></template>
 *   <ColumnChart :labels="months" :series="series" />
 *   <template #footer>Won leads by close date.</template>
 * </ChartCard>
 * Default slot: the chart. #filters: controls above it, which stay usable in every state. #actions: extra header buttons. #footer: a note under the card.
 * columns + rows: the numbers behind the chart. columns: [{ key, label, align?, width?, format?: (value) => string }]; rows: plain objects
 *   (a row with _total: true is drawn as a total). With both, the header gets a Chart / Table switch and v-model:view is 'chart' or 'table'.
 *   Number columns are right-aligned, and a number without a format prints with thousands separators. The chart stays in place, unseen,
 *   behind the table, so the card keeps its height (the table scrolls inside it) and a hidden series is still hidden when you switch back.
 * export-name: adds an Export button that saves those rows as <export-name>.csv (the raw values, not the formatted ones) and emits `export`.
 * loading: whatever is showing stays where it is, dimmed and inert, with a spinner beside the title. Keep passing the old data until the new data
 *   arrives. Only a card with nothing to show yet (loading and empty together) puts the spinner in the body.
 * empty + empty-text: a quiet message in place of the chart or table. #empty-action goes under it (a Clear filters button).
 * error: true, or the message to show. It comes with a Retry button, which emits `retry`. Error wins over empty.
 * The table, empty and error views take the height of the chart they cover, so the page does not jump when a filter returns nothing.
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from './Icon.vue'
import Btn from './Btn.vue'
import Spinner from './Spinner.vue'
import Segmented from './Segmented.vue'
import DataTable from './DataTable.vue'
import EmptyState from './EmptyState.vue'
import { downloadCSV } from '@/lib/actions'
const props = defineProps({
  title: String,
  sub: String,
  icon: String,
  columns: Array,
  rows: Array,
  exportName: String,
  loading: Boolean,
  empty: Boolean,
  emptyText: { type: String, default: 'Nothing to show for these filters' },
  error: [Boolean, String],
})
const view = defineModel('view', { type: String, default: 'chart' })
const emit = defineEmits(['retry', 'export'])

const hasTable = computed(() => Array.isArray(props.columns) && props.columns.length > 0 && Array.isArray(props.rows))
const state = computed(() => (props.error ? 'error' : props.empty ? 'empty' : hasTable.value && view.value === 'table' ? 'table' : 'chart'))
/** Nothing has been drawn yet: the one case where the spinner belongs in the body. */
const firstLoad = computed(() => props.loading && state.value === 'empty')
const VIEWS = [{ key: 'chart', label: 'Chart', icon: 'bar-chart' }, { key: 'table', label: 'Table', icon: 'list' }]

/* ---- the table: same rows, formatted for reading ---- */
const isNum = (v) => typeof v === 'number' && Number.isFinite(v)
const cols = computed(() => (props.columns || []).map((c) => ({ key: c.key, label: c.label ?? c.key, width: c.width, nowrap: true, align: c.align ?? ((props.rows || []).some((r) => isNum(r?.[c.key])) ? 'right' : undefined) })))
/** format is called with the value alone, so a kit formatter with a second argument (money(n, dp)) can be passed as it is. */
const shown = computed(() => (props.rows || []).map((r) => {
  const o = { ...r }
  for (const c of props.columns || []) { const v = r?.[c.key]; o[c.key] = c.format ? c.format(v) : isNum(v) ? v.toLocaleString('en-AU') : v }
  return o
}))
function doExport() {
  const rows = props.rows || []
  downloadCSV(props.exportName, rows, props.columns.map((c) => ({ key: c.key, label: c.label ?? c.key })))
  emit('export', rows)
}

/* ---- the chart stays in the layout, unseen, behind the other views: it holds the card's height and keeps its own state ---- */
const chartEl = ref(null)
const chartH = ref(0) // its height the last time it had data to draw
let ro = null
const measure = (h) => { if (h && (state.value === 'chart' || state.value === 'table')) chartH.value = Math.round(h) }
onMounted(() => {
  if (!chartEl.value) return
  measure(chartEl.value.offsetHeight)
  if (typeof ResizeObserver === 'undefined') return
  ro = new ResizeObserver(([e]) => measure(e.contentRect.height))
  ro.observe(chartEl.value)
})
onBeforeUnmount(() => ro?.disconnect())
/** A chart whose height follows its data shrinks when the data goes: the empty and error views then hold its last height instead. */
const holdH = computed(() => (state.value === 'chart' || !chartH.value ? undefined : chartH.value + 'px'))
/** A short chart (a single segmented bar) would leave no room for rows, so the table then gets a height of its own. */
const tableH = computed(() => (chartH.value >= 200 ? chartH.value : 280))
const dimmed = computed(() => props.loading && !firstLoad.value)
const CELL = 'col-start-1 row-start-1 min-w-0'
const message = computed(() => (typeof props.error === 'string' && props.error ? props.error : 'Check your connection and try again.'))
</script>
<template>
  <section class="min-w-0 rounded-xl border border-line bg-surface shadow-xs" :aria-busy="loading || undefined" :data-state="state">
    <header class="flex flex-wrap items-start gap-x-3 gap-y-2.5 px-5 pt-[18px]">
      <div class="flex min-w-[min(100%,180px)] flex-1 items-start gap-3">
        <div v-if="icon" class="grid size-9 shrink-0 place-items-center rounded-[10px] bg-surface-3 text-ink-2"><Icon :name="icon" /></div>
        <div class="min-w-0 flex-1">
          <h3 class="flex items-center gap-2 text-[15px] font-semibold leading-[22px] text-ink">
            <span class="min-w-0"><slot name="title">{{ title }}</slot></span>
            <Spinner v-if="dimmed" size="sm" />
          </h3>
          <p v-if="sub" class="mt-0.5 text-[13px] leading-[18px] text-ink-3">{{ sub }}</p>
        </div>
      </div>
      <div v-if="$slots.actions || hasTable" class="flex min-h-[30px] items-center gap-2">
        <slot name="actions" />
        <div v-if="hasTable" role="group" aria-label="Show as" class="flex"><Segmented :model-value="view" :items="VIEWS" size="sm" @update:model-value="view = $event" /></div>
        <Btn v-if="hasTable && exportName" size="sm" icon="download" title="Export CSV" :disabled="!rows.length || loading" @click="doExport" />
      </div>
    </header>
    <div class="px-5 pb-5 pt-4">
      <div v-if="$slots.filters" class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2"><slot name="filters" /></div>
      <!-- One grid cell holds every view. While loading, whatever is showing stays put: dimmed, and out of reach of the pointer and the keyboard. -->
      <div data-body :inert="dimmed || undefined" :class="['grid grid-cols-1 transition-opacity duration-200 motion-reduce:transition-none', dimmed && 'opacity-45']" :style="{ minHeight: holdH }">
        <div ref="chartEl" data-chart :class="[CELL, 'self-start', state !== 'chart' && 'invisible']"><slot /></div>
        <div v-if="firstLoad" :class="[CELL, 'grid place-items-center']"><Spinner block label="Loading" /></div>
        <div v-else-if="state === 'error'" role="alert" :class="[CELL, 'grid place-items-center text-center']">
          <div class="px-4 py-5">
            <div class="mx-auto mb-3 grid size-10 place-items-center rounded-full bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-300 [&_svg]:size-5"><Icon name="alert-triangle" /></div>
            <h4 class="text-[14.5px] font-semibold text-ink">This chart did not load</h4>
            <p class="mx-auto mt-1 max-w-[360px] text-[13px] leading-[19px] text-ink-3">{{ message }}</p>
            <Btn class="mt-3.5" size="sm" icon="refresh" @click="emit('retry')">Retry</Btn>
          </div>
        </div>
        <div v-else-if="state === 'empty'" :class="[CELL, 'grid place-items-center']">
          <EmptyState small :icon="icon || 'bar-chart'" :title="emptyText"><template v-if="$slots['empty-action']" #actions><slot name="empty-action" /></template></EmptyState>
        </div>
        <div v-else-if="state === 'table'" :class="[CELL, 'self-start overflow-hidden rounded-lg border border-line']">
          <DataTable bare compact sticky-header :max-height="tableH - 2 + 'px'" :columns="cols" :rows="shown" />
        </div>
      </div>
    </div>
    <div v-if="$slots.footer" class="flex flex-wrap items-center gap-2 rounded-b-xl border-t border-line bg-surface-2 px-5 py-3 text-[12.5px] leading-[18px] text-ink-3"><slot name="footer" /></div>
  </section>
</template>
