<script setup>
/**
 * Date range field: pick the first and last day on a two-month calendar, or use a preset. For list filters use <DateRangeChip>.
 * v-model is [fromISO, toISO] (a one-day range repeats the day) or null.
 * <DateRangeInput v-model="leave" placeholder="Select dates..." :max-days="14" no-weekends />
 * min / max ('today', '+30', ISO), disabled-dates (ISO array, { iso: 'Label' } or (date) => boolean | reason) and no-weekends limit the
 * first and last day; days in between can be anything. max-days caps the length, counting both ends.
 * presets: true picks a set that suits the limits (past, future or both), false hides them, or list your own: names
 * ('Last 7 days', 'This financial year', 'Financial year to date') or { label, from, to }. fy-start-month: 7 = July (Australia).
 * Two months side by side on wide screens, one on small ones. Keyboard: arrows move, Enter picks, Esc closes, Backspace clears.
 */
import { computed, onBeforeUnmount, ref } from 'vue'
import Icon from './Icon.vue'
import CalendarGrid from './CalendarGrid.vue'
import QuickPicks from './QuickPicks.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { TODAY, addDays, addMonths, countDays, dayRules, daysInclusive, endOfMonth, fmtLong, fmtRange, fmtRangeShort, fyOf, fyQuarter, fyQuarterRange, fyRange, parseAny, parseDate, sameDay, startOfMonth, startOfWeek, toISO } from '@/lib/dates'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  placeholder: { type: String, default: 'Select dates...' }, icon: { type: String, default: 'calendar-range' },
  min: String, max: String, disabledDates: [Array, Object, Function], noWeekends: Boolean, maxDays: Number,
  presets: { type: [Boolean, Array], default: true }, months: { type: Number, default: 2 },
  fyStartMonth: { type: Number, default: 7 }, weekStartsOn: { type: Number, default: 1 },
  error: Boolean, disabled: Boolean, clearable: { type: Boolean, default: true }, size: String, width: String,
})
const model = defineModel({ type: Array })

const day = (s) => { const d = parseAny(s); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }
const from = computed(() => day(model.value?.[0]))
const to = computed(() => day(model.value?.[1] || model.value?.[0]))
const lo = computed(() => parseDate(props.min)), hi = computed(() => parseDate(props.max))
const base = computed(() => dayRules({ min: props.min, max: props.max, disabled: props.disabledDates, noWeekends: props.noWeekends }))

// Working selection while the panel is open. The model only changes when a range is complete.
const start = ref(null), end = ref(null), hover = ref(null), cursor = ref(null), view = ref(startOfMonth(TODAY))
const kb = ref(false) // the cursor ring shows only while the keyboard is in use
function limit(d) {
  const why = base.value(d)
  if (why || !props.maxDays || !start.value || end.value) return why
  return daysInclusive(d < start.value ? d : start.value, d < start.value ? start.value : d) > props.maxDays ? `Up to ${props.maxDays} days` : ''
}

// Two months from 800px (two calendars and the presets fit), one below.
const mq = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(min-width: 800px)') : null
const wide = ref(!!mq?.matches)
const onMq = () => (wide.value = !!mq?.matches)
mq?.addEventListener?.('change', onMq)
onBeforeUnmount(() => mq?.removeEventListener?.('change', onMq))
const count = computed(() => (wide.value && props.months > 1 ? 2 : 1))

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 464, maxHeight: 420 })
const clampDay = (d) => (lo.value && d < lo.value ? lo.value : hi.value && d > hi.value ? hi.value : d)
function openPanel() {
  if (props.disabled || open.value) return
  start.value = from.value; end.value = from.value ? to.value : null; hover.value = null
  cursor.value = from.value || clampDay(TODAY)
  let v = startOfMonth(from.value || clampDay(TODAY))
  // A past-only range opens on last month and this month, so the right-hand calendar is not all disabled.
  if (count.value === 2 && hi.value && addMonths(v, 1) > hi.value) v = addMonths(startOfMonth(hi.value), -1)
  view.value = v; kb.value = false
  show()
}
function commit(a, b) { model.value = [toISO(a), toISO(b)]; hide() }
function pick(d) {
  if (!start.value || end.value) { start.value = d; end.value = null; hover.value = null; cursor.value = d; return }
  if (d < start.value) commit(d, start.value)
  else commit(start.value, d)
}
function clear() { model.value = null; start.value = end.value = null; hide() }

// Presets. Each is trimmed to the limits (clamped to min / max, ends stepped off weekends and holidays); one that is then empty or too long is left out.
const sm = () => props.fyStartMonth
const wk = startOfWeek(TODAY)
const quarter = (k) => { const { fy, q } = fyQuarter(TODAY, sm()); const n = fy * 4 + q - 1 + k; return fyQuarterRange(Math.floor(n / 4), (n % 4) + 1, sm()) }
const year = (k) => fyRange(fyOf(TODAY, sm()) + k, sm())
const month = (k) => { const m = addMonths(TODAY, k); return [m, endOfMonth(m)] }
const PRESET = {
  'Today': () => [TODAY, TODAY], 'Yesterday': () => [addDays(TODAY, -1), addDays(TODAY, -1)], 'Tomorrow': () => [addDays(TODAY, 1), addDays(TODAY, 1)],
  'This week': () => [wk, addDays(wk, 6)], 'Last week': () => [addDays(wk, -7), addDays(wk, -1)], 'Next week': () => [addDays(wk, 7), addDays(wk, 13)],
  'Last 7 days': () => [addDays(TODAY, -6), TODAY], 'Last 30 days': () => [addDays(TODAY, -29), TODAY], 'Last 90 days': () => [addDays(TODAY, -89), TODAY],
  'Next 7 days': () => [TODAY, addDays(TODAY, 6)], 'Next 14 days': () => [TODAY, addDays(TODAY, 13)], 'Next 30 days': () => [TODAY, addDays(TODAY, 29)],
  'This month': () => month(0), 'Last month': () => month(-1), 'Next month': () => month(1),
  'This quarter': () => quarter(0), 'Last quarter': () => quarter(-1), 'Next quarter': () => quarter(1),
  'This financial year': () => year(0), 'Last financial year': () => year(-1), 'Financial year to date': () => [year(0)[0], TODAY],
}
const PAST = ['Today', 'Yesterday', 'Last 7 days', 'Last 30 days', 'This month', 'Last month', 'This quarter', 'Last quarter', 'This financial year', 'Last financial year']
const FUTURE = ['Today', 'Tomorrow', 'This week', 'Next week', 'Next 7 days', 'Next 30 days', 'This month', 'Next month', 'Next quarter']
const BOTH = ['Today', 'Last 7 days', 'Last 30 days', 'This month', 'Last month', 'This quarter', 'Last quarter', 'This financial year', 'Last financial year']
function fit([a, b]) {
  if (lo.value && a < lo.value) a = lo.value
  if (hi.value && b > hi.value) b = hi.value
  for (let i = 0; a <= b && base.value(a) && i < 400; i++) a = addDays(a, 1)
  for (let i = 0; b >= a && base.value(b) && i < 400; i++) b = addDays(b, -1)
  return a > b || (props.maxDays && daysInclusive(a, b) > props.maxDays) ? null : [a, b]
}
const presetList = computed(() => {
  if (props.presets === false) return []
  const names = Array.isArray(props.presets) ? props.presets : hi.value && hi.value <= TODAY ? PAST : lo.value && lo.value >= TODAY ? FUTURE : BOTH
  return names.map((p) => {
    const r = typeof p === 'string' ? PRESET[p]?.() : [day(p.from), day(p.to || p.from)]
    const f = r?.[0] && r[1] ? fit(r) : null
    return f && { label: typeof p === 'string' ? p : p.label, r: f }
  }).filter(Boolean)
})
const presetItems = computed(() => presetList.value.map(({ label, r }) => ({ label, hint: fmtRangeShort(r[0], r[1]), on: sameDay(start.value, r[0]) && sameDay(end.value, r[1]) })))

// Footer: the range (or the live preview while choosing the last day) with its length.
const tally = (a, b) => {
  const n = daysInclusive(a, b)
  const w = props.noWeekends || props.disabledDates ? countDays(a, b, base.value) : n
  return `${n} ${n === 1 ? 'day' : 'days'}` + (w !== n ? ` (${w} working ${w === 1 ? 'day' : 'days'})` : '')
}
const foot = computed(() => {
  const a = start.value, b = end.value || (a && hover.value)
  if (a && b) { const [x, y] = b < a ? [b, a] : [a, b]; return `${fmtRange(x, y)} · ${tally(x, y)}` }
  if (a) return `${fmtLong(a)}, now pick the last day`
  return 'Pick the first day'
})

function follow() { // keep the cursor's month on screen
  const c = startOfMonth(cursor.value), last = addMonths(view.value, count.value - 1)
  if (c < view.value) view.value = c
  else if (c > last) view.value = addMonths(c, 1 - count.value)
}
function onKey(e) {
  if (props.disabled) return
  if (!open.value) {
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); openPanel(); kb.value = true }
    else if ((e.key === 'Backspace' || e.key === 'Delete') && from.value && props.clearable) { e.preventDefault(); clear() }
    return
  }
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key]
  if (step || e.key === 'PageUp' || e.key === 'PageDown') {
    e.preventDefault(); kb.value = true
    const c = cursor.value || TODAY
    if (step) cursor.value = addDays(c, step)
    else { const m = addMonths(c, e.key === 'PageUp' ? -1 : 1); cursor.value = new Date(m.getFullYear(), m.getMonth(), Math.min(c.getDate(), endOfMonth(m).getDate())) }
    if (start.value && !end.value) hover.value = limit(cursor.value) ? null : cursor.value
    follow()
  } else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (cursor.value && !limit(cursor.value)) pick(cursor.value) }
  else if (e.key === 'Tab') hide()
}
</script>
<template>
  <div ref="trigger" v-bind="$attrs" role="combobox" :tabindex="disabled ? -1 : 0" aria-haspopup="dialog" :aria-expanded="open" :aria-disabled="disabled || undefined" :aria-invalid="error || undefined"
    :style="width && { width }" @click="open ? hide() : openPanel()" @keydown="onKey"
    :class="[INPUT_SHELL, shellSize(size), 'select-none outline-none', disabled ? 'cursor-not-allowed !bg-surface-2 !shadow-none' : 'cursor-pointer', open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong']">
    <Icon :name="icon" :class="open && '!text-brand-600'" />
    <span :class="['min-w-0 flex-1 truncate', from ? 'num' : 'text-ink-4', from && disabled && 'text-ink-3']">{{ from ? fmtRange(from, to) : placeholder }}</span>
    <button v-if="from && clearable && !disabled" type="button" tabindex="-1" title="Clear" aria-label="Clear dates" class="grid size-5 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5"
      @click.stop="clear"><Icon name="x" /></button>
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="{ ...style, width: 'auto' }" role="dialog" aria-label="Choose dates" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" @mousedown="(e) => e.target.tagName !== 'SELECT' && e.preventDefault()" @mousemove="kb = false">
        <div class="flex max-sm:flex-col">
          <CalendarGrid v-for="i in count" :key="i" :class="i > 1 && 'border-l border-line'" :view="addMonths(view, i - 1)" :nav="count === 1 ? 'both' : i === 1 ? 'prev' : 'next'" :hide-outside="count > 1"
            :range-start="start" :range-end="end" :hover="hover" :focus-date="kb ? cursor : null" :min="lo" :max="hi" :disabled-date="limit" :week-starts-on="weekStartsOn"
            @update:view="(v) => (view = addMonths(v, 1 - i))" @pick="pick" @hover="(d) => (hover = d)" />
          <QuickPicks v-if="presetItems.length" title="Presets" :items="presetItems" @pick="(i) => commit(...presetList[i].r)" />
        </div>
        <div class="flex flex-wrap items-center gap-x-1.5 gap-y-1 border-t border-line bg-surface-2 px-3 py-2.5 text-[12px]" aria-live="polite">
          <span class="num text-ink-3">{{ foot }}</span>
          <span class="flex-1" />
          <span v-if="maxDays" class="text-[11.5px] text-ink-4">Up to {{ maxDays }} days</span>
          <button v-if="from && clearable" type="button" class="rounded-md px-2 py-1 font-medium text-ink-3 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="clear">Clear</button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
