<script setup>
/**
 * Editable rows with typed columns and running totals: quote lines, payment instalments, packing lists.
 * <LineItemGrid v-model="rows" :new-row="() => ({ description: '', qty: 1, price: 0 })" :columns="[
 *   { key: 'description', label: 'Description', required: true }, { key: 'qty', label: 'Qty', type: 'number', width: '80px' },
 *   { key: 'price', label: 'Unit price', type: 'money', width: '130px' },
 *   { key: 'total', label: 'Total', type: 'money', width: '130px', compute: (r) => r.qty * r.price, total: 'sum' }]" />
 * v-model: an array of row objects. The grid never changes them in place: every edit emits a new array with a new object for that row.
 * columns: [{ key, label, type, width, align, placeholder, options, precision, required, validate, compute, format, total, editable }]
 *   type: text (default) | number | money | percent | select (options: strings or { label, value }).
 *   compute: (row) => value makes a read-only derived column. format: (value, row) => string overrides how a value is shown.
 *   total: 'sum' or (rows) => value puts a figure in the footer. validate: (value, row) => true or a message. editable: false or (row) => Boolean.
 * new-row: () => row, used by the Add button and by Enter on the last row. Without it rows cannot be added.
 * derive: (row, key) => patch, for linked fields. It runs after an edit to `key` and its result is merged into the row
 *   (cost or markup sets sell; sell sets markup).
 * row-key: the field that identifies a row (default 'id'; new rows get one). min-width: the table scrolls sideways below it,
 *   and the row buttons then stay pinned to the right edge so Edit, Save and the bin are always in reach.
 * removable (default on), duplicable, reorderable (up and down buttons, or Alt + arrow keys). min-rows: that many rows cannot be removed.
 * confirm-remove (default on): the bin asks "Remove row 3?" in the row itself, and only Remove takes the row away.
 *   Cancel, Esc or a click anywhere else backs out. Set it to false to remove at once.
 * row-edit: every row is locked until its Edit button, or a double-click, opens it, so nothing is changed by accident.
 *   One row is open at a time. Save or Enter keeps the changes; Cancel or Esc puts the row back as it was.
 *   A new row opens ready to type and cancelling it takes it away again. A row with a problem cannot be saved.
 * readonly: a plain table with the same formatting. add-label, total-label, empty-text, label (accessible name).
 * Keys: Tab moves across; Enter and the down arrow move down the column, Shift + Enter and the up arrow move up; Esc restores the cell.
 * Emits change { index, key, value, row }, add, remove, duplicate, move, and with row-edit: row-edit { index, row },
 *   row-save { index, row, previous } and row-cancel { index, row }.
 * Slots: #cell-<key>="{ row, index, value, update, editing }" for a custom cell, #footer="{ rows, totals, invalid }" beside the Add button.
 * Exposes validate(): shows every problem, focuses the first one and returns the list. Also editRow(index), saveRow() and cancelRow().
 */
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
import { money } from '@/lib/format'
const props = defineProps({
  columns: { type: Array, required: true },
  newRow: Function,
  derive: Function,
  rowKey: { type: String, default: 'id' },
  minWidth: { type: String, default: '560px' },
  removable: { type: Boolean, default: true },
  confirmRemove: { type: Boolean, default: true },
  rowEdit: Boolean,
  duplicable: Boolean,
  reorderable: Boolean,
  minRows: { type: Number, default: 0 },
  readonly: Boolean,
  addLabel: { type: String, default: 'Add line' },
  totalLabel: { type: String, default: 'Total' },
  emptyText: { type: String, default: 'No lines yet' },
  label: { type: String, default: 'Line items' },
})
const rows = defineModel({ type: Array, default: () => [] })
const emit = defineEmits(['change', 'add', 'remove', 'duplicate', 'move', 'row-edit', 'row-save', 'row-cancel'])
const root = ref(null)

const NUMERIC = ['number', 'money', 'percent']
const cols = computed(() => props.columns.map((c) => {
  const type = c.type || 'text', numeric = NUMERIC.includes(type)
  return { ...c, type, numeric, right: c.align ? c.align === 'right' : numeric }
}))
const keyOf = (row, i) => row?.[props.rowKey] ?? i
const canEdit = (row, c, i) => !props.readonly && !c.compute && (!props.rowEdit || isOpen(row, i)) && (typeof c.editable === 'function' ? !!c.editable(row) : c.editable !== false)
const valueOf = (row, c) => (c.compute ? c.compute(row) : row[c.key])
const optLabel = (c, v) => { const o = (c.options || []).find((x) => (typeof x === 'object' ? x.value : x) === v); return o == null ? String(v) : typeof o === 'object' ? o.label : String(o) }
function fmt(v, c, row) {
  if (c.format) return c.format(v, row || {})
  if (v == null || v === '') return ''
  if (!c.numeric) return c.type === 'select' ? optLabel(c, v) : String(v)
  const n = Number(v)
  if (!Number.isFinite(n)) return ''
  if (c.type === 'money') return money(n, c.precision ?? 2)
  if (c.type === 'percent') return n.toFixed(c.precision ?? 1) + '%'
  return n.toLocaleString('en-AU', { maximumFractionDigits: c.precision ?? 2 })
}
const totals = computed(() => Object.fromEntries(cols.value.filter((c) => c.total).map((c) => [c.key,
  typeof c.total === 'function' ? c.total(rows.value) : rows.value.reduce((s, r) => s + (Number(valueOf(r, c)) || 0), 0)])))
const hasTotals = computed(() => cols.value.some((c) => c.total))

/* ---- editing: the focused cell shows the raw text; every other cell shows the formatted value ---- */
const edit = ref(null) // { id, key, text, before }
const touched = reactive(new Set())
const showAll = ref(false)
const isEditing = (row, i, c) => edit.value?.id === keyOf(row, i) && edit.value.key === c.key
const rawText = (row, c) => (row[c.key] == null ? '' : String(row[c.key]))
function parse(c, text) {
  if (!c.numeric) return text
  const t = String(text).replace(/[$,%\s]/g, '')
  if (t === '') return null
  return /^-?(\d+\.?\d*|\.\d+)$/.test(t) ? Number(t) : NaN
}
function commit(i, c, value) {
  const row = rows.value[i]
  if (!row || row[c.key] === value) return
  const next = { ...row, [c.key]: value }
  if (props.derive) Object.assign(next, props.derive(next, c.key) || {})
  const out = rows.value.slice(); out[i] = next
  rows.value = out
  emit('change', { index: i, key: c.key, value, row: next })
}
function onFocus(row, i, c, e) { edit.value = { id: keyOf(row, i), key: c.key, text: rawText(row, c), before: row[c.key] }; nextTick(() => e.target.select?.()) }
function onInput(i, c, e) {
  if (edit.value) edit.value.text = e.target.value
  const v = parse(c, e.target.value)
  if (!Number.isNaN(v)) commit(i, c, v) // half-typed numbers ("1.", "-") wait; the last good value stays in the row
}
function onBlur(row, i, c) {
  touched.add(`${keyOf(row, i)}:${c.key}`)
  // Money is stored to its precision so totals never carry stray fractions of a cent.
  if (c.type === 'money' && typeof row[c.key] === 'number') { const p = 10 ** (c.precision ?? 2); commit(i, c, Math.round(row[c.key] * p) / p) }
  edit.value = null
}
function focusCell(i, key) {
  nextTick(() => {
    const el = root.value?.querySelector(`[data-cell="${i}:${key}"]`) || root.value?.querySelector(`[data-row="${i}"] [data-cell]`)
    el?.focus()
  })
}
function onKey(row, i, c, e) {
  const last = rows.value.length - 1
  if (e.altKey && props.reorderable && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) { e.preventDefault(); move(i, e.key === 'ArrowUp' ? -1 : 1, c.key) }
  else if (props.rowEdit) { // only this row is open: Enter keeps it, Esc puts it back
    if (e.key === 'Enter') { e.preventDefault(); saveRow() } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cancelRow() }
  }
  else if (e.key === 'Enter') { e.preventDefault(); if (e.shiftKey) { if (i > 0) focusCell(i - 1, c.key) } else if (i < last) focusCell(i + 1, c.key); else if (props.newRow) add(c.key); else e.target.blur() }
  else if (c.type !== 'select' && e.key === 'ArrowDown' && i < last) { e.preventDefault(); focusCell(i + 1, c.key) }
  else if (c.type !== 'select' && e.key === 'ArrowUp' && i > 0) { e.preventDefault(); focusCell(i - 1, c.key) }
  else if (e.key === 'Escape' && edit.value && rows.value[i]?.[c.key] !== edit.value.before) {
    e.stopPropagation() // a changed cell uses Esc to restore itself; an unchanged one lets it through (to close a modal)
    commit(i, c, edit.value.before); edit.value.text = edit.value.before == null ? '' : String(edit.value.before)
  }
}

/* ---- rows ---- */
function freshKey() { const n = rows.value.map((r) => Number(r[props.rowKey])).filter(Number.isFinite); return (n.length ? Math.max(...n) : 0) + 1 }
const firstKey = computed(() => cols.value.find((c) => !c.compute && c.editable !== false)?.key)
function add(focusKey) {
  if (!props.newRow || props.readonly) return
  if (open.value && !saveRow()) return
  const row = { ...props.newRow() }
  if (row[props.rowKey] == null) row[props.rowKey] = freshKey()
  // The parent owns the array, so rows.value is still the old one until it re-renders: work from `next`.
  const next = [...rows.value, row]
  rows.value = next
  if (props.rowEdit) open.value = { id: row[props.rowKey], before: null, isNew: true }
  emit('add', { row, index: next.length - 1 })
  focusCell(next.length - 1, typeof focusKey === 'string' ? focusKey : firstKey.value)
}
const canRemove = computed(() => props.removable && !props.readonly && rows.value.length > props.minRows)
/* Removing asks first, in the row: `confirming` is the key of the row whose bin was pressed. */
const confirming = ref(null)
function askRemove(i) {
  if (!canRemove.value) return
  if (!props.confirmRemove) return remove(i)
  confirming.value = keyOf(rows.value[i], i)
  nextTick(() => root.value?.querySelector('[data-confirm-remove]')?.focus())
}
function cancelRemove(i) {
  confirming.value = null
  if (i != null) nextTick(() => root.value?.querySelector(`[data-row="${i}"] [data-remove]`)?.focus()) // back to the bin it came from
}
// A click anywhere outside the question backs out. (Focus alone is not enough: Safari does not focus a button on click.)
const outside = (e) => { if (!e.target.closest?.('[data-confirm-bar]')) confirming.value = null }
watch(confirming, (v) => { document.removeEventListener('pointerdown', outside, true); if (v != null) document.addEventListener('pointerdown', outside, true) })
onBeforeUnmount(() => document.removeEventListener('pointerdown', outside, true))
function remove(i) {
  if (!canRemove.value) return
  confirming.value = null
  const row = rows.value[i]
  if (isOpen(row, i)) open.value = null
  const next = rows.value.filter((_, k) => k !== i)
  rows.value = next
  emit('remove', { row, index: i })
  if (next.length) focusCell(Math.min(i, next.length - 1), firstKey.value)
}
function duplicate(i) {
  const row = { ...rows.value[i], [props.rowKey]: freshKey() }
  const out = rows.value.slice(); out.splice(i + 1, 0, row)
  rows.value = out
  emit('duplicate', { row, index: i + 1 })
  focusCell(i + 1, firstKey.value)
}
function move(i, dir, focusKey) {
  const j = i + dir
  if (j < 0 || j >= rows.value.length) return
  const out = rows.value.slice(); [out[i], out[j]] = [out[j], out[i]]
  rows.value = out
  emit('move', { from: i, to: j, row: out[j] })
  if (focusKey) focusCell(j, focusKey)
}

/* ---- row-edit: one row is open for editing at a time; the rest are locked ---- */
const open = ref(null) // { id, before, isNew }
const isOpen = (row, i) => open.value != null && open.value.id === keyOf(row, i)
const openIndex = () => (open.value ? rows.value.findIndex((r, k) => keyOf(r, k) === open.value.id) : -1)
const focusAction = (i, what) => nextTick(() => root.value?.querySelector(`[data-row="${i}"] [data-${what}]`)?.focus())
/** Finish the cell being typed in, as leaving it would (Enter and the Save button close the row without a blur). */
function settle() {
  const e = edit.value
  if (!e) return
  const i = rows.value.findIndex((r, k) => keyOf(r, k) === e.id), c = cols.value.find((x) => x.key === e.key)
  if (i >= 0 && c) onBlur(rows.value[i], i, c); else edit.value = null
}
function editRow(i, focusKey) {
  if (!props.rowEdit || props.readonly || !rows.value[i] || isOpen(rows.value[i], i)) return
  if (open.value && !saveRow()) return // the row being edited has a problem: stay there
  const row = rows.value[i]
  open.value = { id: keyOf(row, i), before: { ...row }, isNew: false }
  emit('row-edit', { index: i, row })
  focusCell(i, focusKey || firstKey.value)
}
/** Close the open row and keep its changes. Returns false, pointing at the first problem, when the row is not valid. */
function saveRow() {
  const i = openIndex()
  if (i < 0) { open.value = null; return true }
  settle()
  const bad = invalid.value.filter((x) => x.index === i)
  if (bad.length) { bad.forEach((x) => touched.add(`${open.value.id}:${x.key}`)); focusCell(i, bad[0].key); return false }
  const previous = open.value.before
  open.value = null
  nextTick(() => emit('row-save', { index: i, row: rows.value[i], previous })) // after the last cell's value has landed
  focusAction(i, 'edit')
  return true
}
/** Close the open row and put it back as it was. A row that was just added is taken away again. */
function cancelRow() {
  const i = openIndex(), was = open.value
  open.value = null; edit.value = null
  if (i < 0 || !was) return
  cols.value.forEach((c) => touched.delete(`${was.id}:${c.key}`))
  const out = rows.value.slice()
  if (was.isNew) out.splice(i, 1); else out[i] = was.before
  rows.value = out
  emit('row-cancel', { index: i, row: was.isNew ? null : was.before })
  if (!was.isNew) focusAction(i, 'edit')
}
function onDblClick(row, i, e) {
  if (props.rowEdit && !isOpen(row, i) && !e.target.closest('button, [data-confirm-bar]')) editRow(i, e.target.closest('td')?.dataset.col)
}

/* ---- validation ---- */
function problem(row, c) {
  if (c.compute || props.readonly) return ''
  const v = row[c.key]
  if (c.required && (v == null || v === '')) return `${c.label} is required`
  if (c.validate) { const r = c.validate(v, row); if (r !== true && r) return String(r) }
  return ''
}
const invalid = computed(() => rows.value.flatMap((row, i) => cols.value.map((c) => ({ index: i, key: c.key, message: problem(row, c) })).filter((p) => p.message)))
const shownProblem = (row, i, c) => (showAll.value || touched.has(`${keyOf(row, i)}:${c.key}`) ? problem(row, c) : '')
function validate() {
  showAll.value = true
  const first = invalid.value[0]
  if (first && props.rowEdit) editRow(first.index, first.key) // a locked row has to open before its cell can take focus
  if (first) focusCell(first.index, first.key)
  return invalid.value
}
defineExpose({ validate, focusCell, add, editRow, saveRow, cancelRow })

const hasActions = computed(() => !props.readonly && (props.removable || props.duplicable || props.rowEdit))
// Room for the row's buttons (30px each): edit, duplicate and bin, or Save and Cancel while a row is open.
const actionsWidth = computed(() => Math.max((props.rowEdit ? 1 : 0) + (props.duplicable ? 1 : 0) + (props.removable ? 1 : 0), props.rowEdit ? 2 : 1) * 30 + 12 + 'px')
// When the table is wider than its container the actions column sticks to the right edge, with a soft shadow over what scrolls under it.
const scroller = ref(null)
const wide = ref(false)
let ro = null
onMounted(() => {
  const measure = () => { const el = scroller.value; wide.value = !!el && el.scrollWidth > el.clientWidth + 1 }
  measure()
  if (typeof ResizeObserver !== 'undefined' && scroller.value) { ro = new ResizeObserver(measure); ro.observe(scroller.value); ro.observe(scroller.value.firstElementChild) }
})
onBeforeUnmount(() => ro?.disconnect())
const PIN = 'sticky right-0 z-[1] shadow-[-10px_0_10px_-10px_rgba(16,24,40,.2)] dark:shadow-[-10px_0_10px_-10px_rgba(0,0,0,.7)]'
const FIELD = '!bg-surface shadow-[inset_0_0_0_1px_var(--color-line-strong)]' // in an open row the cells look like fields
const CELL = 'h-9 w-full min-w-0 rounded-md bg-transparent px-2.5 text-[13px] text-ink outline-none placeholder:text-ink-4 hover:bg-surface-2 focus:bg-surface focus:shadow-[inset_0_0_0_1.5px_var(--color-brand-500)] dark:hover:bg-surface-3'
// A select cell's choices; one that may be left empty gets a first row that clears it.
const selectOptions = (c) => [...(c.required ? [] : [{ value: null, label: c.placeholder || 'Select' }]), ...(c.options || [])]
const BAD = '!shadow-[inset_0_0_0_1.5px_var(--color-red-500)]'
const TH = 'h-9 whitespace-nowrap border-b border-line bg-surface-2 px-3 text-[11.5px] font-semibold text-ink-3'
</script>
<template>
  <div ref="root" class="min-w-0 overflow-hidden rounded-[10px] border border-line bg-surface">
    <!-- relative: the visually hidden header labels are absolutely positioned and would otherwise escape this scroller and widen the page. -->
    <div ref="scroller" class="relative overflow-x-auto scrollbar-thin">
      <table class="w-full border-separate border-spacing-0" :style="{ minWidth }" :aria-label="label">
        <thead>
          <tr>
            <th v-if="reorderable && !readonly" :class="[TH, 'w-[52px]']"><span class="sr-only">Order</span></th>
            <th v-for="c in cols" :key="c.key" scope="col" :style="c.width && { width: c.width }" :class="[TH, c.right ? 'text-right' : 'text-left']">
              {{ c.label }}<span v-if="c.required && !readonly" class="ml-0.5 text-red-600 dark:text-red-400">*</span>
            </th>
            <th v-if="hasActions" :class="[TH, wide && PIN]" :style="{ width: actionsWidth }"><span class="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in rows" :key="keyOf(row, i)" :data-row="i" :data-open="isOpen(row, i) || undefined" @dblclick="onDblClick(row, i, $event)"
            :class="['group/row', confirming === keyOf(row, i) ? '[&>td]:bg-red-50 dark:[&>td]:bg-red-500/10' : isOpen(row, i) ? '[&>td]:bg-brand-50' : rowEdit && !readonly && 'hover:[&>td]:bg-surface-2 dark:hover:[&>td]:bg-surface-3']">
            <td v-if="reorderable && !readonly" class="border-b border-line px-1 text-ink-4 group-last/row:border-b-0">
              <span class="inline-flex">
                <button type="button" class="grid size-6 place-items-center rounded hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:opacity-30 [&_svg]:size-3.5" :title="`Move row ${i + 1} up`" :disabled="i === 0" @click="move(i, -1)"><Icon name="chevron-up" /></button>
                <button type="button" class="grid size-6 place-items-center rounded hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:opacity-30 [&_svg]:size-3.5" :title="`Move row ${i + 1} down`" :disabled="i === rows.length - 1" @click="move(i, 1)"><Icon name="chevron-down" /></button>
              </span>
            </td>
            <td v-for="c in cols" :key="c.key" :data-col="c.key" :class="['border-b border-line p-0.5 group-last/row:border-b-0', c.right && 'text-right']">
              <slot :name="`cell-${c.key}`" :row="row" :index="i" :value="valueOf(row, c)" :update="(v) => commit(i, c, v)" :editing="canEdit(row, c, i)">
                <span v-if="!canEdit(row, c, i)" :class="['block truncate px-2.5 py-2 text-[13px]', c.right && 'num', c.compute ? 'font-semibold text-ink' : 'text-ink-2']">{{ fmt(valueOf(row, c), c, row) || (readonly || (rowEdit && !c.compute) ? '-' : '') }}</span>
                <SelectMenu v-else-if="c.type === 'select'" :data-cell="`${i}:${c.key}`" :model-value="row[c.key] ?? null" :options="selectOptions(c)" :placeholder="c.placeholder || 'Select'" variant="bare"
                  :aria-label="`${c.label}, row ${i + 1}`" :aria-invalid="!!shownProblem(row, i, c) || undefined" :title="shownProblem(row, i, c) || undefined"
                  :class="[CELL, 'cursor-pointer data-[open]:bg-surface data-[open]:shadow-[inset_0_0_0_1.5px_var(--color-brand-500)]', rowEdit && FIELD, shownProblem(row, i, c) && BAD]"
                  @change="(v) => commit(i, c, v ?? null)" @blur="onBlur(row, i, c)" @keydown="(e) => onKey(row, i, c, e)" />
                <input v-else :data-cell="`${i}:${c.key}`" type="text" :inputmode="c.numeric ? 'decimal' : undefined" autocomplete="off"
                  :value="isEditing(row, i, c) ? edit.text : fmt(row[c.key], c, row)" :placeholder="c.placeholder" :aria-label="`${c.label}, row ${i + 1}`"
                  :aria-invalid="!!shownProblem(row, i, c) || undefined" :title="shownProblem(row, i, c) || undefined"
                  :class="[CELL, c.right && 'num text-right', rowEdit && FIELD, shownProblem(row, i, c) && BAD]"
                  @focus="onFocus(row, i, c, $event)" @input="onInput(i, c, $event)" @blur="onBlur(row, i, c)" @keydown="onKey(row, i, c, $event)" />
              </slot>
            </td>
            <td v-if="hasActions" :class="['border-b border-line bg-surface px-1 text-right group-last/row:border-b-0', wide ? PIN : 'relative']">
              <span v-if="isOpen(row, i)" class="inline-flex gap-0.5">
                <Btn data-save variant="primary" size="sm" icon="check" :title="`Save row ${i + 1}`" @click="saveRow()" />
                <Btn variant="ghost" size="sm" icon="x" :title="`Cancel changes to row ${i + 1}`" @click="cancelRow()" />
              </span>
              <span v-else class="inline-flex opacity-60 focus-within:opacity-100 group-hover/row:opacity-100">
                <Btn v-if="rowEdit" data-edit variant="ghost" size="sm" icon="edit" :title="`Edit row ${i + 1}`" @click="editRow(i)" />
                <Btn v-if="duplicable" variant="ghost" size="sm" icon="copy" :title="`Duplicate row ${i + 1}`" @click="duplicate(i)" />
                <Btn v-if="removable" data-remove variant="ghost" size="sm" icon="trash" :title="canRemove ? `Remove row ${i + 1}` : `At least ${minRows} ${minRows === 1 ? 'row is' : 'rows are'} needed`" :disabled="!canRemove" :aria-expanded="confirmRemove ? confirming === keyOf(row, i) : undefined" @click="askRemove(i)" />
              </span>
              <!-- The question sits over the end of its own row, so it is clear which row goes and nothing else moves. -->
              <span v-if="confirming === keyOf(row, i)" data-confirm-bar role="group" :aria-label="`Remove row ${i + 1}?`" @keydown.esc.stop.prevent="cancelRemove(i)"
                class="absolute right-1 top-1/2 z-[2] flex -translate-y-1/2 items-center gap-1 whitespace-nowrap rounded-lg border border-red-200 bg-surface py-px pl-2.5 pr-px text-[12.5px] font-medium text-ink shadow-md dark:border-red-500/40">
                Remove row {{ i + 1 }}?
                <Btn data-confirm-remove variant="danger-solid" size="sm" class="ml-1" @click="remove(i)">Remove</Btn>
                <Btn variant="ghost" size="sm" @click="cancelRemove(i)">Cancel</Btn>
              </span>
            </td>
          </tr>
          <tr v-if="!rows.length">
            <td :colspan="cols.length + (hasActions ? 1 : 0) + (reorderable && !readonly ? 1 : 0)" class="px-3 py-7 text-center text-[13px] text-ink-4">{{ emptyText }}</td>
          </tr>
        </tbody>
        <tfoot v-if="hasTotals && rows.length">
          <tr>
            <td v-if="reorderable && !readonly" class="border-t border-line-strong bg-surface-2" />
            <td v-for="(c, k) in cols" :key="c.key" :class="['border-t border-line-strong bg-surface-2 px-3 py-2.5 text-[13px]', c.right && 'text-right']">
              <b v-if="c.total" class="num font-semibold text-ink">{{ fmt(totals[c.key], c, null) }}</b>
              <span v-else-if="k === 0" class="font-semibold text-ink-2">{{ totalLabel }}</span>
            </td>
            <td v-if="hasActions" :class="['border-t border-line-strong bg-surface-2', wide && PIN]" />
          </tr>
        </tfoot>
      </table>
    </div>
    <div v-if="(newRow && !readonly) || $slots.footer || (invalid.length && showAll)" class="flex flex-wrap items-center gap-x-3 gap-y-2 border-t border-line px-2.5 py-2">
      <Btn v-if="newRow && !readonly" variant="ghost" size="sm" icon="plus" @click="add()">{{ addLabel }}</Btn>
      <span v-if="invalid.length && showAll" role="alert" class="inline-flex items-center gap-1.5 text-[12.5px] font-medium text-red-700 dark:text-red-300 [&_svg]:size-3.5">
        <Icon name="alert-circle" />{{ invalid.length }} {{ invalid.length === 1 ? 'cell needs' : 'cells need' }} attention
      </span>
      <span class="flex-1" />
      <slot name="footer" :rows="rows" :totals="totals" :invalid="invalid" />
    </div>
  </div>
</template>
