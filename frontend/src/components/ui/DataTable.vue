<script setup>
/**
 * <DataTable :columns="cols" :rows="rows" check row-to="/companies/1">
 *   <template #toolbar><Toolbar .../></template>
 *   <template #cell-name="{ row }"><div class="font-semibold">{{ row.name }}</div></template>
 *   <template #footer><Pager :to="25" :total="82" /></template>
 * </DataTable>
 * columns: [{ key, label, align: 'right'|'center', width, sort: 'asc'|'desc'|true, nowrap, class }]
 * A provided cell slot always wins (render nothing to leave the cell blank); without a slot, empty values show a dash.
 * rows may include: _group (group header text), _total (bold total row), _muted, _checked, _class, _noCheck (no checkbox on this row).
 * rowTo: string or (row) => string. bare: no card wrapper.
 * Sorting: give columns `sort: true | 'asc' | 'desc'` and listen to @sort="(key) => ..." (useTable does this for you).
 * `check` draws real checkboxes; @select emits the selected ids. Pass :selected-ids to control the selection from outside (useTable does).
 * expandable: a chevron at the start of each row opens a detail row drawn by #expand="{ row }" (rows with _noExpand have none).
 *   v-model:expanded holds the open row ids; `single` keeps one open at a time. Emits expand { row, open }.
 * sticky-header: the rows scroll inside `max-height` (default 480px) and the column headings stay in view.
 * resizable: drag the edge of a heading to set that column's width (arrow keys when it has focus, double-click to reset).
 *   The table then scrolls sideways when the columns add up to more than its box. Emits resize { key, width }.
 */
import { computed, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from './Icon.vue'
import EmptyState from './EmptyState.vue'
import Checkbox from './Checkbox.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  columns: { type: Array, required: true },
  rows: { type: Array, default: () => [] },
  check: Boolean,
  rowTo: [String, Function],
  compact: Boolean,
  bare: Boolean,
  stickyFirst: Boolean,
  selectable: Boolean,
  selectedIds: Array,
  expandable: Boolean,
  single: Boolean,
  stickyHeader: Boolean,
  maxHeight: { type: String, default: '480px' },
  resizable: Boolean,
})
const emit = defineEmits(['sort', 'select', 'expand', 'resize'])
const internal = ref(new Set())
const selected = computed(() => (props.selectedIds ? new Set(props.selectedIds) : internal.value))
const setSel = (s) => { internal.value = s; emit('select', [...s]) }
const allSelected = computed(() => { const rows = props.rows.filter((r) => r._group == null && !r._noCheck); return rows.length > 0 && rows.every((r) => selected.value.has(r.id ?? r)) })
const checkable = () => props.rows.filter((r) => r._group == null && !r._noCheck)
function toggleAll() { const s = new Set(selected.value); if (allSelected.value) checkable().forEach((r) => s.delete(r.id ?? r)); else checkable().forEach((r) => s.add(r.id ?? r)); setSel(s) }
function toggleOne(r) { const s = new Set(selected.value); const k = r.id ?? r; s.has(k) ? s.delete(k) : s.add(k); setSel(s) }
defineExpose({ selected, resetWidths: () => resetWidths() })
const router = useRouter()
const go = (row) => { const to = typeof props.rowTo === 'function' ? props.rowTo(row) : props.rowTo; if (to) router.push(to) }
const align = (c) => (c.align === 'right' ? 'text-right' : c.align === 'center' ? 'text-center' : 'text-left')
const blank = (v) => v == null || v === ''

/* ---- expandable rows ---- */
const expanded = defineModel('expanded', { type: Array, default: () => [] })
const rowKey = (row, ri) => row.id ?? ri
const isOpen = (row, ri) => expanded.value.includes(rowKey(row, ri))
function toggleRow(row, ri) {
  const k = rowKey(row, ri), open = !isOpen(row, ri)
  expanded.value = open ? (props.single ? [k] : [...expanded.value, k]) : expanded.value.filter((x) => x !== k)
  emit('expand', { row, open })
}
const span = computed(() => props.columns.length + (props.check ? 1 : 0) + (props.expandable ? 1 : 0))

/* ---- resizable columns: the first drag freezes every column at its current width, then one column changes ---- */
const table = ref(null)
const widths = ref(null) // { key: px } once a column has been resized
const MIN_W = 64
function freeze() {
  if (widths.value) return widths.value
  const z = currentZoom(), w = {}
  table.value?.querySelectorAll('thead th[data-col]').forEach((th) => { w[th.dataset.col] = Math.round(th.getBoundingClientRect().width / z) })
  return (widths.value = w)
}
const colStyle = (c) => (widths.value?.[c.key] ? { width: widths.value[c.key] + 'px' } : c.width ? { width: c.width } : undefined)
const tableStyle = computed(() => {
  if (!widths.value) return undefined
  const extra = (props.check ? 44 : 0) + (props.expandable ? 40 : 0)
  return { tableLayout: 'fixed', width: props.columns.reduce((t, c) => t + (widths.value[c.key] || MIN_W), extra) + 'px', minWidth: '100%' }
})
function setWidth(c, px) { widths.value = { ...freeze(), [c.key]: Math.max(MIN_W, Math.round(px)) }; emit('resize', { key: c.key, width: widths.value[c.key] }) }
let drag = null
function onDragMove(e) { if (drag) setWidth(drag.c, drag.start + (e.clientX - drag.x) / currentZoom()) }
function onDragEnd() { drag = null; window.removeEventListener('pointermove', onDragMove); window.removeEventListener('pointerup', onDragEnd); document.body.style.userSelect = '' }
function startResize(c, e) {
  e.preventDefault()
  drag = { c, x: e.clientX, start: freeze()[c.key] }
  document.body.style.userSelect = 'none' // no text selection while dragging
  window.addEventListener('pointermove', onDragMove); window.addEventListener('pointerup', onDragEnd)
}
function resizeKey(c, e) {
  const step = e.shiftKey ? 40 : 16
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); setWidth(c, freeze()[c.key] + (e.key === 'ArrowRight' ? step : -step)) }
}
function resetWidths() { widths.value = null; emit('resize', { key: null, width: null }) }
onBeforeUnmount(onDragEnd)
</script>
<template>
  <component :is="bare ? 'div' : 'section'" :class="!bare && 'min-w-0 overflow-hidden rounded-xl border border-line bg-surface shadow-xs'">
    <slot name="head" />
    <slot name="toolbar" />
    <!-- With a sticky header the rows scroll in this box, so it takes keyboard focus (not every browser makes a scroller focusable). -->
    <div v-if="rows.length" :class="['overflow-x-auto', stickyHeader && 'overflow-y-auto outline-none focus-visible:focus-ring']" :style="stickyHeader && { maxHeight }"
      :tabindex="stickyHeader ? 0 : undefined" :role="stickyHeader ? 'region' : undefined" :aria-label="stickyHeader ? 'Table rows, scrollable' : undefined">
      <table ref="table" class="w-full border-separate border-spacing-0 text-[13.5px]" :style="tableStyle">
        <thead>
          <tr>
            <th v-if="expandable" :class="['h-10 w-10 border-b border-line bg-surface-2', stickyHeader && 'sticky top-0 z-[2]']" />
            <th v-if="check" :class="['h-10 w-11 border-b border-line bg-surface-2 pl-4 text-left', stickyHeader && 'sticky top-0 z-[2]']"><Checkbox :checked="allSelected" @click="toggleAll" /></th>
            <th v-for="c in columns" :key="c.key" :data-col="c.key" :style="colStyle(c)"
              :class="['h-10 whitespace-nowrap border-b border-line bg-surface-2 px-4 text-xs font-semibold text-ink-3', align(c), c.class, c.sort && 'cursor-pointer select-none outline-none hover:text-ink focus-visible:text-ink focus-visible:shadow-[inset_0_0_0_2px_var(--color-brand-500)]', stickyHeader && 'sticky top-0 z-[2]', resizable && !stickyHeader && 'relative', widths && 'overflow-hidden text-ellipsis']"
              :tabindex="c.sort ? 0 : undefined" :aria-sort="c.sort === 'asc' ? 'ascending' : c.sort === 'desc' ? 'descending' : undefined"
              @click="c.sort && emit('sort', c.key)" @keydown.enter.self.prevent="c.sort && emit('sort', c.key)" @keydown.space.self.prevent="c.sort && emit('sort', c.key)">
              <span class="inline-flex items-center gap-1">{{ c.label }}
                <Icon v-if="c.sort" :name="c.sort === 'asc' ? 'arrow-up' : c.sort === 'desc' ? 'arrow-down' : 'chevrons-up-down'" class="!size-[13px] text-ink-4" />
              </span>
              <span v-if="resizable" role="separator" aria-orientation="vertical" tabindex="0" :aria-label="`Resize the ${c.label || c.key} column`" :title="`Drag to resize. Double-click to reset.`"
                class="group/rz absolute inset-y-0 right-0 flex w-2.5 cursor-col-resize touch-none justify-end outline-none" @click.stop @pointerdown="startResize(c, $event)" @dblclick.stop="resetWidths" @keydown="resizeKey(c, $event)">
                <i class="h-full w-px bg-line group-hover/rz:w-0.5 group-hover/rz:bg-brand-500 group-focus-visible/rz:w-0.5 group-focus-visible/rz:bg-brand-500" />
              </span>
            </th>
          </tr>
        </thead>
        <tbody>
          <template v-for="(row, ri) in rows" :key="ri">
            <tr v-if="row._group != null">
              <td :colspan="span" class="border-b border-line bg-surface-2 px-4 py-2 text-[12.5px] font-semibold text-ink-2">
                <slot name="group" :row="row">{{ row._group }}</slot>
              </td>
            </tr>
            <tr v-else :class="['group/row', rowTo && 'cursor-pointer', row._class]" @click="rowTo && go(row)">
              <td v-if="expandable" :class="['w-10 border-b border-line pl-2 group-hover/row:bg-surface-2', !isOpen(row, ri) && 'group-last/row:border-b-0']" @click.stop>
                <button v-if="!row._noExpand && !row._total" type="button" :aria-expanded="isOpen(row, ri)" :aria-label="isOpen(row, ri) ? 'Hide details' : 'Show details'" @click="toggleRow(row, ri)"
                  class="grid size-7 place-items-center rounded-md text-ink-4 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring [&_svg]:size-4">
                  <Icon name="chevron-right" :class="['transition-transform motion-reduce:transition-none', isOpen(row, ri) && 'rotate-90']" />
                </button>
              </td>
              <td v-if="check" class="w-11 border-b border-line pl-4 group-last/row:border-b-0 group-hover/row:bg-surface-2" @click.stop>
                <Checkbox v-if="!row._noCheck" :checked="row._checked || selected.has(row.id ?? row)" @click="toggleOne(row)" />
              </td>
              <td v-for="c in columns" :key="c.key"
                :class="['border-b border-line px-4 align-middle text-ink-2 group-last/row:border-b-0 group-hover/row:bg-surface-2', compact ? 'py-2' : 'py-3', align(c),
                  (c.align === 'right' || c.nowrap) && 'whitespace-nowrap', c.align === 'right' && 'num', row._total && 'border-t bg-surface-2 font-semibold text-ink', row._muted && 'text-ink-4', widths && 'overflow-hidden text-ellipsis whitespace-nowrap', c.class]">
                <slot v-if="$slots[`cell-${c.key}`]" :name="`cell-${c.key}`" :row="row" :value="row[c.key]" />
                <template v-else><span v-if="blank(row[c.key])" class="text-ink-4">-</span><template v-else>{{ row[c.key] }}</template></template>
              </td>
            </tr>
            <tr v-if="expandable && row._group == null && isOpen(row, ri)">
              <td :colspan="span" class="border-b border-line bg-surface-2 px-4 py-3.5"><slot name="expand" :row="row" /></td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
    <slot v-else name="empty"><EmptyState icon="inbox" title="Nothing here yet" small /></slot>
    <div v-if="$slots.footer" class="flex items-center gap-3 border-t border-line px-4 py-3 text-[13px] text-ink-3"><slot name="footer" /></div>
  </component>
</template>
