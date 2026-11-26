<script setup>
defineOptions({ inheritAttrs: false })
/**
 * Filter chip that opens a date-range picker with presets.
 * <DateRangeChip label="Close date" />  <DateRangeChip label="Activity" preset="Last 30 days" />  <DateRangeChip label="Bump-in" future />
 * `future` swaps the presets for forward-looking ones (Next 7 days, Next month, Next quarter...). For a form field use <DateRangeInput>.
 * Wired to a useTable() range filter: <DateRangeChip :table="t" name="close" label="Close date" /> (filter value = [fromISO, toISO] or null).
 * Standalone: listen to @change="([from, to]) => ..." (ISO strings, or null when cleared).
 */
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
import CalendarGrid from './CalendarGrid.vue'
import QuickPicks from './QuickPicks.vue'
import { usePopover } from './usePopover'
import { TODAY, addDays, fmtLong, fmtShort, startOfWeek, toISO, parseAny } from '@/lib/dates'
const props = defineProps({ label: { type: String, required: true }, preset: String, future: Boolean, table: Object, name: String })
const emit = defineEmits(['change'])
const PRESETS = [
  ['Today', () => [TODAY, TODAY]],
  ['This week', () => [startOfWeek(TODAY), addDays(startOfWeek(TODAY), 6)]],
  ['Last 7 days', () => [addDays(TODAY, -6), TODAY]],
  ['Last 30 days', () => [addDays(TODAY, -29), TODAY]],
  ['Next 30 days', () => [TODAY, addDays(TODAY, 29)]],
  ['This month', () => [new Date(TODAY.getFullYear(), TODAY.getMonth(), 1), new Date(TODAY.getFullYear(), TODAY.getMonth() + 1, 0)]],
  ['Next month', () => [new Date(TODAY.getFullYear(), TODAY.getMonth() + 1, 1), new Date(TODAY.getFullYear(), TODAY.getMonth() + 2, 0)]],
  ['This quarter', () => { const q = Math.floor(TODAY.getMonth() / 3) * 3; return [new Date(TODAY.getFullYear(), q, 1), new Date(TODAY.getFullYear(), q + 3, 0)] }],
  ['This financial year', () => { const y = TODAY.getMonth() >= 6 ? TODAY.getFullYear() : TODAY.getFullYear() - 1; return [new Date(y, 6, 1), new Date(y + 1, 5, 30)] }],
]
const FUTURE_PRESETS = [
  ['Today', () => [TODAY, TODAY]],
  ['This week', () => [startOfWeek(TODAY), addDays(startOfWeek(TODAY), 6)]],
  ['Next week', () => [addDays(startOfWeek(TODAY), 7), addDays(startOfWeek(TODAY), 13)]],
  ['Next 7 days', () => [TODAY, addDays(TODAY, 6)]],
  ['Next 30 days', () => [TODAY, addDays(TODAY, 29)]],
  ['This month', () => [new Date(TODAY.getFullYear(), TODAY.getMonth(), 1), new Date(TODAY.getFullYear(), TODAY.getMonth() + 1, 0)]],
  ['Next month', () => [new Date(TODAY.getFullYear(), TODAY.getMonth() + 1, 1), new Date(TODAY.getFullYear(), TODAY.getMonth() + 2, 0)]],
  ['Next quarter', () => { const q = Math.floor(TODAY.getMonth() / 3) * 3 + 3; return [new Date(TODAY.getFullYear(), q, 1), new Date(TODAY.getFullYear(), q + 3, 0)] }],
  ['This financial year', PRESETS[8][1]],
]
if (props.future) PRESETS.splice(0, PRESETS.length, ...FUTURE_PRESETS)
const initial = PRESETS.find(([l]) => l === props.preset)
const start = ref(initial ? initial[1]()[0] : null)
const end = ref(initial ? initial[1]()[1] : null)
const presetName = ref(props.preset || '')
const hover = ref(null)
const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 464, maxHeight: 400 })
const active = computed(() => !!start.value)
// Short hint for a preset's range: "6 Oct", "5-11 Oct", "30 Sep-6 Oct"; whole months spanning more than one month read "Oct-Dec".
const MON = (d) => fmtShort(d).split(' ')[1]
const wholeMonths = (a, b) => a.getDate() === 1 && addDays(b, 1).getDate() === 1
const hint = ([a, b]) => {
  if (toISO(a) === toISO(b)) return fmtShort(a)
  const sameMonth = a.getMonth() === b.getMonth() && a.getFullYear() === b.getFullYear()
  if (sameMonth) return `${a.getDate()}-${fmtShort(b)}`
  return wholeMonths(a, b) ? `${MON(a)}-${MON(b)}` : `${fmtShort(a)}-${fmtShort(b)}`
}
const quickItems = computed(() => PRESETS.map(([label, f]) => ({ label, hint: hint(f()), on: presetName.value === label })))
const text = computed(() => presetName.value || (start.value ? (end.value && end.value - start.value ? `${fmtShort(start.value)} - ${fmtShort(end.value)}` : fmtShort(start.value)) : ''))
/** Push the current range into the table filter (and emit it) straight away; the watch below covers programmatic changes. */
function sync() {
  const val = start.value ? [toISO(start.value), toISO(end.value || start.value)] : null
  if (props.table && props.name) { props.table.filters[props.name] = val; props.table.page.value = 1 }
  emit('change', val)
}
function usePreset([l, f]) { const [a, b] = f(); start.value = a; end.value = b; presetName.value = l; sync(); hide() }
function pick(d) {
  presetName.value = ''
  if (!start.value || end.value) { start.value = d; end.value = null; return } // first click: wait for the end date (or Apply)
  if (d < start.value) { end.value = start.value; start.value = d } else end.value = d
  sync()
}
function clear(e) { e?.stopPropagation?.(); e?.preventDefault?.(); start.value = end.value = null; presetName.value = ''; hover.value = null; sync(); hide() }
function apply() { if (start.value && !end.value) end.value = start.value; sync(); hide() }
// Closing the panel (Apply, Esc, click outside) applies a half-picked range as a single day.
watch(open, (o) => { if (!o && start.value && !end.value) { end.value = start.value; sync() } })
// Follow the table when something else changes the filter (the page's Clear link, "Clear filters", a saved view).
const key = (v) => (v ? v.join('|') : '')
watch(() => props.table && props.name ? props.table.filters[props.name] : undefined, (v) => {
  const mine = start.value ? [toISO(start.value), toISO(end.value || start.value)] : null
  if (key(v) === key(mine)) return
  if (!v) { start.value = end.value = null; presetName.value = '' }
  else { start.value = parseAny(v[0]); end.value = parseAny(v[1]); presetName.value = PRESETS.find(([, f]) => { const [a, b] = f(); return toISO(a) === v[0] && toISO(b) === v[1] })?.[0] || '' }
})
</script>
<template>
  <button ref="trigger" v-bind="$attrs" type="button" @click="open ? hide() : show()"
    :class="['inline-flex h-7 items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 text-[13px] font-medium transition-colors [&_svg]:size-3.5',
      active ? 'border-brand-100 bg-brand-50 text-brand-700' : 'border-line bg-surface text-ink-2 hover:border-line-strong', open && 'border-brand-500']" :aria-expanded="open" aria-haspopup="dialog">
    <Icon name="calendar" />{{ label }}<template v-if="active"><span class="text-brand-600/60">·</span><span class="font-semibold">{{ text }}</span></template>
    <span v-if="active" role="button" title="Clear" class="-my-1 -mr-1.5 grid size-6 place-items-center rounded-full hover:bg-brand-100 [&_svg]:!size-3.5" @pointerdown.stop @click.stop.prevent="clear"><Icon name="x" /></span>
    <Icon v-else name="chevron-down" class="text-ink-4" />
  </button>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="{ ...style, width: 'auto' }" role="dialog" :aria-label="label" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg">
        <div class="flex max-sm:flex-col">
          <CalendarGrid :range-start="start" :range-end="end" :hover="hover" @pick="pick" @hover="(d) => (hover = d)" />
          <QuickPicks :items="quickItems" @pick="(i) => usePreset(PRESETS[i])" />
        </div>
        <div class="flex flex-wrap items-center gap-1.5 border-t border-line bg-surface-2 px-3 py-2.5 text-[12px]">
          <span class="text-ink-3">{{ start ? (end ? `${fmtLong(start)} - ${fmtLong(end)}` : `${fmtLong(start)} - pick an end day or Apply`) : 'Pick a start day' }}</span>
          <span class="flex-1" />
          <button v-if="start" type="button" class="rounded-md px-2 py-1 font-medium text-ink-3 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="clear">Clear</button>
          <button type="button" class="rounded-md bg-brand-500 px-2.5 py-1 font-semibold text-on-brand hover:bg-brand-600" @click="apply">Apply</button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
