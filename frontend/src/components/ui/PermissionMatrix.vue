<script setup>
/**
 * Permission grid: rows of permissions or modules against columns of roles or access levels.
 * <PermissionMatrix :columns="roles" :rows="rows" toggle-all :legend="[['lock', 'Admin: always granted'], ['on', 'Granted'], ['off', 'Not granted']]"
 *   @toggle="({ row, col }) => flip(row, col)" @column="({ col, on }) => setAll(col, on)" />
 * columns: [{ label, sub, shade, width, key, click, lockTitle }]. click turns the heading into a button (edit the role); shade tints the column.
 * rows: [{ title, sub, icon, key, group, cells: ['lock' | 'role' | 'on' | 'off'] }], one cell per column.
 * A row whose group differs from the row before it starts a section with that heading.
 * Cell states: on and off toggle. role is on because the role grants it (a softer tick) and toggles too.
 * lock is granted and fixed: it is not a button, and its tooltip says why (the column's lockTitle, or lock-title).
 * The parent owns the data: a click only emits toggle { row, col, rowIndex, colIndex }.
 * toggle-all adds a "Select all" row; its boxes emit column { col, colIndex, on } with the state to give every unlocked cell in that column.
 * readonly: nothing can be clicked. total: { label, values: [] } adds a bold last row. legend: [[state, label]] goes in the footer.
 * title and sub (or the #head slot) put a heading above the grid. Extra last column: extra-label and #extra="{ row }". #footer-right sits beside the legend.
 * The arrow keys move between cells, and the first column stays in place while the grid scrolls sideways.
 */
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  columns: { type: Array, required: true },
  rows: { type: Array, required: true },
  title: String,
  sub: String,
  firstLabel: { type: String, default: 'Permission' },
  firstMin: { type: String, default: '200px' },
  total: Object,
  legend: Array,
  extraLabel: String,
  extraWidth: String,
  wrapHead: Boolean,
  toggleAll: Boolean,
  allLabel: { type: String, default: 'Select all' },
  readonly: Boolean,
  lockTitle: { type: String, default: 'Locked: this cannot be changed here' },
})
const emit = defineEmits(['toggle', 'column'])
const table = ref(null)

/** Consecutive rows with the same group become one section (a <tbody> with a heading row). */
const sections = computed(() => {
  const out = []
  props.rows.forEach((r, ri) => {
    const group = r.group || ''
    if (!out.length || out[out.length - 1].group !== group) out.push({ group, rows: [] })
    out[out.length - 1].rows.push({ r, ri })
  })
  return out
})
const span = computed(() => props.columns.length + (props.extraLabel ? 1 : 0))
const state = (s) => (s === 'on' || s === 'role' || s === 'lock' ? s : 'off')
/** A whole column, ignoring locked cells: on | mixed | off, or lock when nothing in it can change. */
function colState(ci) {
  const open = props.rows.map((r) => state(r.cells?.[ci])).filter((s) => s !== 'lock')
  if (!open.length) return 'lock'
  const on = open.filter((s) => s !== 'off').length
  return on === open.length ? 'on' : on ? 'mixed' : 'off'
}
const name = (r, c, s) => `${r.title}, ${c?.label}: ${SAY[s]}`

// Arrow keys step to the next cell that is a button in that direction (locked cells are passed over).
function onArrow(e) {
  const step = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key]
  const from = e.target.closest?.('[data-r]')
  if (!step || !from) return
  let r = +from.dataset.r, c = +from.dataset.c
  for (;;) {
    r += step[0]; c += step[1]
    if (r < -1 || r >= props.rows.length || c < 0 || c >= props.columns.length) return
    const to = table.value.querySelector(`[data-r="${r}"][data-c="${c}"]`)
    if (to) { e.preventDefault(); to.focus(); return }
  }
}

const BOX = 'inline-grid size-4 shrink-0 place-items-center rounded border-[1.5px] align-middle [&_svg]:size-3'
const LOOK = {
  on: 'border-brand-500 bg-brand-500 text-on-brand',
  mixed: 'border-brand-500 bg-brand-500 text-on-brand',
  role: 'border-brand-200 bg-brand-100 text-brand-700',
  lock: 'border-line-strong bg-surface-3 text-ink-3',
  off: 'border-line-strong bg-surface',
}
const SAY = { on: 'on', off: 'off', role: 'on, from the role', lock: 'on, locked' }
const TIP = { on: 'Granted. Click to remove', off: 'Not granted. Click to grant', role: 'Granted by the role. Click to change' }
const HIT = 'group/cell mx-auto grid size-8 place-items-center rounded-md hover:bg-surface-3 focus-visible:focus-ring dark:hover:bg-line'
const TH = 'bg-surface-2 text-xs font-semibold text-ink-3'
const TD = 'border-t border-line group-hover/row:bg-surface-2 dark:group-hover/row:bg-surface-3'
const FIRST = 'sticky left-0 z-[1] min-w-[min(var(--pm-first),46vw)] py-2 pl-5 pr-2 text-left max-sm:pl-4'
</script>
<template>
  <section class="min-w-0 overflow-hidden rounded-xl border border-line bg-surface shadow-xs" :style="{ '--pm-first': firstMin }">
    <slot name="head">
      <div v-if="title || sub" class="border-b border-line px-5 py-4 max-sm:px-4">
        <h3 v-if="title" class="text-[15px] font-semibold leading-[22px] text-ink">{{ title }}</h3>
        <p v-if="sub" class="mt-0.5 text-[13px] leading-[18px] text-ink-3">{{ sub }}</p>
      </div>
    </slot>
    <div class="overflow-x-auto">
      <table ref="table" class="w-full border-separate border-spacing-0 text-[13.5px]" @keydown="onArrow">
        <thead>
          <tr>
            <th scope="col" :class="[TH, FIRST, '!z-[2] h-10']">{{ firstLabel }}</th>
            <th v-for="c in columns" :key="c.key ?? c.label" scope="col" :style="c.width && { width: c.width }"
              :class="[TH, 'min-w-[72px] px-1 text-center', wrapHead ? 'py-2.5 align-bottom text-[11.5px] leading-[15px]' : 'h-10 whitespace-nowrap px-2']">
              <button v-if="c.click && !readonly" type="button" class="rounded px-1 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring dark:hover:bg-line" :title="`Edit ${c.label}`" @click="c.click(c)">{{ c.label }}<span v-if="c.sub" class="mt-0.5 block font-medium text-ink-4">{{ c.sub }}</span></button>
              <template v-else>{{ c.label }}<span v-if="c.sub" class="mt-0.5 block font-medium text-ink-4">{{ c.sub }}</span></template>
            </th>
            <th v-if="extraLabel" scope="col" :class="[TH, 'h-10 px-3 text-left', wrapHead && 'align-bottom']" :style="extraWidth && { width: extraWidth }">{{ extraLabel }}</th>
          </tr>
          <tr v-if="toggleAll && !readonly && rows.length">
            <th scope="row" :class="[TH, FIRST, 'border-t border-line !py-1 font-semibold']">{{ allLabel }}</th>
            <td v-for="(c, ci) in columns" :key="c.key ?? c.label" :class="[TH, 'border-t border-line px-1 py-1 text-center']">
              <button v-if="colState(ci) !== 'lock'" type="button" role="checkbox" :aria-checked="colState(ci) === 'mixed' ? 'mixed' : colState(ci) === 'on'" :aria-label="`${allLabel}: ${c.label}`"
                :title="colState(ci) === 'on' ? `Clear every one for ${c.label}` : `Grant every one for ${c.label}`" data-r="-1" :data-c="ci" :class="HIT" @click="emit('column', { col: c, colIndex: ci, on: colState(ci) !== 'on' })">
                <span :class="[BOX, LOOK[colState(ci)], colState(ci) === 'off' && 'group-hover/cell:border-brand-500']"><Icon v-if="colState(ci) !== 'off'" :name="colState(ci) === 'mixed' ? 'minus' : 'check'" /></span>
              </button>
              <span v-else role="img" :aria-label="`${c.label}: locked`" :title="c.lockTitle || lockTitle" class="mx-auto grid size-8 cursor-not-allowed place-items-center"><span :class="[BOX, LOOK.lock]"><Icon name="check" /></span></span>
            </td>
            <td v-if="extraLabel" :class="[TH, 'border-t border-line']" />
          </tr>
        </thead>
        <tbody v-for="(sec, si) in sections" :key="si">
          <tr v-if="sec.group">
            <th scope="rowgroup" :class="[FIRST, 'eyebrow border-t border-line bg-surface-2 !py-1.5']">{{ sec.group }}</th>
            <td :colspan="span" class="border-t border-line bg-surface-2" />
          </tr>
          <tr v-for="{ r, ri } in sec.rows" :key="r.key ?? r.title" class="group/row">
            <th scope="row" :class="[TD, FIRST, 'bg-surface font-normal text-ink-2']">
              <div class="flex items-center gap-2">
                <Icon v-if="r.icon" :name="r.icon" class="!size-[15px] text-ink-4" />
                <div class="min-w-0"><div class="font-medium text-ink">{{ r.title }}</div><div v-if="r.sub" class="mt-px text-[12.5px] text-ink-3">{{ r.sub }}</div></div>
              </div>
            </th>
            <td v-for="(c, ci) in columns" :key="c.key ?? c.label" :class="[TD, 'px-1 py-1 text-center', c.shade && 'bg-surface-2']">
              <button v-if="!readonly && state(r.cells?.[ci]) !== 'lock'" type="button" :aria-pressed="state(r.cells?.[ci]) !== 'off'" :aria-label="name(r, c, state(r.cells?.[ci]))" :title="TIP[state(r.cells?.[ci])]"
                :data-r="ri" :data-c="ci" :data-state="state(r.cells?.[ci])" :class="HIT" @click="emit('toggle', { row: r, col: c, rowIndex: ri, colIndex: ci })">
                <span :class="[BOX, LOOK[state(r.cells?.[ci])], state(r.cells?.[ci]) === 'off' && 'group-hover/cell:border-brand-500']"><Icon v-if="state(r.cells?.[ci]) !== 'off'" name="check" /></span>
              </button>
              <span v-else role="img" :aria-label="name(r, c, state(r.cells?.[ci]))" :title="state(r.cells?.[ci]) === 'lock' ? c.lockTitle || lockTitle : undefined" :data-state="state(r.cells?.[ci])"
                :class="['mx-auto grid size-8 place-items-center', state(r.cells?.[ci]) === 'lock' && !readonly && 'cursor-not-allowed']">
                <span :class="[BOX, LOOK[state(r.cells?.[ci])]]"><Icon v-if="state(r.cells?.[ci]) !== 'off'" name="check" /></span>
              </span>
            </td>
            <td v-if="extraLabel" :class="[TD, 'px-3 py-2']"><slot name="extra" :row="r" /></td>
          </tr>
        </tbody>
        <tbody v-if="!rows.length">
          <tr><td :colspan="span + 1" class="border-t border-line px-5 py-6 text-center text-[13px] text-ink-3">Nothing to grant yet.</td></tr>
        </tbody>
        <tfoot v-if="total">
          <tr>
            <th scope="row" :class="[FIRST, 'border-t border-line bg-surface-2 font-semibold text-ink']">{{ total.label }}</th>
            <td v-for="(v, i) in total.values" :key="i" class="num border-t border-line bg-surface-2 px-1 py-2 text-center font-semibold text-ink">{{ v }}</td>
            <td v-if="extraLabel" class="border-t border-line bg-surface-2" />
          </tr>
        </tfoot>
      </table>
    </div>
    <div v-if="legend || $slots['footer-right']" class="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line bg-surface-2 px-5 py-3.5 max-sm:px-4">
      <div v-if="legend" class="flex flex-wrap items-center gap-x-[18px] gap-y-1.5 text-[12.5px] text-ink-3">
        <span v-for="[s, l] in legend" :key="l" class="inline-flex items-center gap-1.5"><span :class="[BOX, LOOK[state(s)]]" aria-hidden="true"><Icon v-if="state(s) !== 'off'" name="check" /></span>{{ l }}</span>
      </div>
      <span class="flex-1" />
      <slot name="footer-right" />
    </div>
  </section>
</template>
