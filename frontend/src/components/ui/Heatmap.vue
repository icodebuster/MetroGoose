<script setup>
/**
 * A grid of values shaded by size: people by week, days by hour. Darker means more.
 * <Heatmap :cols="['Wk 40', 'Wk 41', 'Wk 42']" :rows="[{ label: 'Workshop', values: [32, 38, 44] }, { label: 'Graphics', values: [12, 0, 26] }]" :capacity="40" />
 * rows: [{ label, sub?, values: number[] }], one value per column. cols: the column headings.
 * Shading runs in five steps of the brand colour from 0 to `max` (the largest value by default); a zero or missing cell stays plain.
 * capacity: values above it are flagged red as "over", and the scale then runs from 0 to capacity.
 * format: (n) => string for the text in a cell and the read-out. values="false" hides the numbers (hover still shows them).
 * unit: word for the read-out and legend ("hours"). label-header: heading of the first column. label-width / cell-height: px.
 * totals: adds a total column. legend: the scale key under the grid (default on).
 * clickable: cells become buttons and emit `select` with { row, col, value, rowIndex, colIndex }. Scrolls sideways when the columns do not fit.
 */
import { computed, ref } from 'vue'
const props = defineProps({
  rows: { type: Array, required: true },
  cols: { type: Array, required: true },
  max: Number,
  capacity: Number,
  format: Function,
  values: { type: Boolean, default: true },
  unit: { type: String, default: '' },
  labelHeader: { type: String, default: '' },
  labelWidth: { type: Number, default: 150 },
  cellHeight: { type: Number, default: 36 },
  totals: Boolean,
  legend: { type: Boolean, default: true },
  clickable: Boolean,
})
const emit = defineEmits(['select'])
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const num = (v) => Math.max(0, Number(v) || 0)
const top = computed(() => props.capacity ?? props.max ?? Math.max(...props.rows.flatMap((r) => (r.values || []).map(num)), 0))
/** Share of the brand colour mixed into the surface, per step. The same recipe gives light tints in light mode and deep ones in dark mode. */
const MIX = [0, 12, 28, 45, 64, 100]
const level = (v) => (!v || !top.value ? 0 : props.capacity != null && v > props.capacity ? 6 : Math.max(1, Math.min(5, Math.ceil((v / top.value) * 5 - 1e-9))))
const paint = (lv) => (lv >= 1 && lv <= 5 ? { backgroundColor: `color-mix(in oklab, var(--color-brand-500) ${MIX[lv]}%, var(--color-surface))` } : undefined)
const CELL = { 0: 'bg-surface-2 text-ink-4', 5: 'text-on-brand', 6: 'bg-red-50 text-red-700 ring-[1.5px] ring-inset ring-red-400 dark:bg-red-500/15 dark:text-red-300 dark:ring-red-500/60' }
const cellClass = (lv) => CELL[lv] || 'text-ink'
const grid = computed(() => props.rows.map((r, ri) => ({ ...r, ri, cells: props.cols.map((c, ci) => { const v = num(r.values?.[ci]); return { ci, v, lv: level(v) } }), total: (r.values || []).reduce((s, v) => s + num(v), 0) })))
const say = (r, c) => `${r.label}, ${props.cols[c.ci]}: ${fmt(c.v)}${props.unit ? ' ' + props.unit : ''}${c.lv === 6 ? ' (over)' : ''}`
const active = ref(null)
const stepLabel = (i) => { const lo = Math.round(((i - 1) / 5) * top.value), hi = Math.round((i / 5) * top.value); return `${fmt(lo)} to ${fmt(hi)}` }
const template = computed(() => `${props.labelWidth}px repeat(${props.cols.length}, minmax(44px, 1fr))${props.totals ? ' 64px' : ''}`)
</script>
<template>
  <div class="min-w-0">
    <div class="overflow-x-auto scrollbar-thin">
      <div role="table" class="grid gap-1 text-[12.5px]" :style="{ gridTemplateColumns: template, minWidth: labelWidth + cols.length * 48 + (totals ? 68 : 0) + 'px' }">
        <div role="row" class="contents">
          <div role="columnheader" class="sticky left-0 z-[1] flex items-end bg-surface pb-1 text-[11.5px] font-semibold text-ink-3">{{ labelHeader }}</div>
          <div v-for="(c, ci) in cols" :key="ci" role="columnheader" :class="['truncate pb-1 text-center text-[11.5px] font-semibold', active?.ci === ci ? 'text-ink' : 'text-ink-3']">{{ c }}</div>
          <div v-if="totals" role="columnheader" class="pb-1 text-right text-[11.5px] font-semibold text-ink-3">Total</div>
        </div>
        <div v-for="r in grid" :key="r.ri" role="row" class="contents">
          <div role="rowheader" class="sticky left-0 z-[1] flex min-w-0 flex-col justify-center bg-surface pr-2" :style="{ height: cellHeight + 'px' }">
            <span :class="['truncate font-medium', active?.ri === r.ri ? 'text-ink' : 'text-ink-2']">{{ r.label }}</span>
            <span v-if="r.sub" class="truncate text-[11.5px] leading-4 text-ink-3">{{ r.sub }}</span>
          </div>
          <component :is="clickable ? 'button' : 'div'" v-for="c in r.cells" :key="c.ci" role="cell" :type="clickable ? 'button' : undefined" :title="say(r, c)" :aria-label="say(r, c)"
            :style="{ height: cellHeight + 'px', ...paint(c.lv) }" @pointerenter="active = { ri: r.ri, ci: c.ci }" @pointerleave="active = null" @click="clickable && emit('select', { row: rows[r.ri], col: cols[c.ci], value: c.v, rowIndex: r.ri, colIndex: c.ci })"
            :class="['num grid place-items-center rounded-md font-semibold transition-shadow', cellClass(c.lv), clickable && 'focus-visible:focus-ring', active?.ri === r.ri && active?.ci === c.ci && 'shadow-[0_0_0_2px_var(--color-ink)]']">
            <template v-if="values">{{ c.v ? fmt(c.v) : '' }}</template>
          </component>
          <div v-if="totals" role="cell" class="num flex items-center justify-end font-semibold text-ink">{{ fmt(r.total) }}</div>
        </div>
      </div>
    </div>
    <div v-if="legend && top" class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[12px] text-ink-3">
      <span class="inline-flex items-center gap-1.5">
        {{ fmt(0) }}
        <span class="inline-flex gap-0.5"><i v-for="i in 5" :key="i" class="block h-3 w-5 rounded-[3px]" :style="paint(i)" :title="stepLabel(i)" /></span>
        {{ fmt(top) }}{{ unit ? ' ' + unit : '' }}
      </span>
      <span class="inline-flex items-center gap-1.5"><i class="block h-3 w-5 rounded-[3px] border border-line bg-surface-2" />None</span>
      <span v-if="capacity != null" class="inline-flex items-center gap-1.5"><i :class="['block h-3 w-5 rounded-[3px]', CELL[6]]" />Over {{ fmt(capacity) }}</span>
    </div>
  </div>
</template>
