<script setup>
/**
 * Financial period picker: a whole financial year, a quarter or a month of one, for reports, budgets and invoice runs.
 * Australian years by default: FY2027 = 1 Jul 2026 - 30 Jun 2027, Q1 = Jul-Sep, Q2 = Oct-Dec, Q3 = Jan-Mar, Q4 = Apr-Jun.
 * v-model is { from, to, label, kind } or null: { from: '2026-10-01', to: '2026-12-31', label: 'Q2 FY2027', kind: 'quarter' }.
 * kind: year | quarter | month | ytd (financial year to date). A model with only from / to is read back and labelled.
 * <FinancialPeriodPicker v-model="period" :kinds="['quarter']" max="today" />
 * kinds limits the modes (Year | Quarter | Month). fy-start-month moves the year (4 = April, 1 = calendar year); prefix renames 'FY'.
 * min / max ('today', ISO) disable periods entirely outside them. years-back / years-ahead size the year grid around this FY.
 * Keyboard: arrows move, Enter picks, Page up / Page down change the year, Esc closes.
 */
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
import Segmented from './Segmented.vue'
import QuickPicks from './QuickPicks.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { MONTHS, TODAY, daysInclusive, endOfMonth, fmtRange, fmtRangeShort, fyMonths, fyOf, fyQuarter, fyQuarterRange, fyRange, parseAny, parseDate, sameDay, toISO } from '@/lib/dates'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  placeholder: { type: String, default: 'Select period...' }, icon: { type: String, default: 'calendar-range' },
  kinds: { type: Array, default: () => ['year', 'quarter', 'month'] }, fyStartMonth: { type: Number, default: 7 }, prefix: { type: String, default: 'FY' },
  yearsBack: { type: Number, default: 3 }, yearsAhead: { type: Number, default: 1 }, min: String, max: String, presets: { type: Boolean, default: true },
  error: Boolean, disabled: Boolean, clearable: { type: Boolean, default: true }, size: String, width: String,
})
const model = defineModel({ type: Object })

const sm = () => props.fyStartMonth
const name = (fy) => `${props.prefix}${fy}`
const monthSpan = (a, b) => (a.getFullYear() === b.getFullYear() ? `${MONTHS[a.getMonth()]} - ${MONTHS[b.getMonth()]} ${b.getFullYear()}` : `${MONTHS[a.getMonth()]} ${a.getFullYear()} - ${MONTHS[b.getMonth()]} ${b.getFullYear()}`)
/** A period: year (n unused), quarter (n = 1-4) or month (n = 0-11, in FY order), or the FY to date. */
function period(kind, fy, n) {
  if (kind === 'quarter') { const [a, b] = fyQuarterRange(fy, n, sm()); return { kind, fy, n, from: a, to: b, label: `Q${n} ${name(fy)}` } }
  if (kind === 'month') { const a = fyMonths(fy, sm())[n]; return { kind, fy, n, from: a, to: endOfMonth(a), label: `${MONTHS[a.getMonth()]} ${a.getFullYear()} (${name(fy)})` } }
  const [a, b] = fyRange(fy, sm())
  if (kind === 'ytd') return { kind, fy, from: a, to: TODAY < b ? TODAY : b, label: `${name(fy)} to date` }
  return { kind: 'year', fy, from: a, to: b, label: name(fy) }
}
const curFy = computed(() => fyOf(TODAY, sm()))
const lo = computed(() => parseDate(props.min)), hi = computed(() => parseDate(props.max))
const off = (p) => !!((hi.value && p.from > hi.value) || (lo.value && p.to < lo.value))
const current = (p) => p.from <= TODAY && TODAY <= p.to

// The model, read back: from / to are enough; kind and label are filled in when they are missing.
const day = (s) => { const d = parseAny(s); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }
function match(a, b) {
  const fy = fyOf(a, sm()), { q } = fyQuarter(a, sm())
  const tries = [period('year', fy), period('ytd', fy), period('quarter', fy, q), period('month', fy, fyMonths(fy, sm()).findIndex((m) => m.getMonth() === a.getMonth()))]
  return tries.find((p) => sameDay(p.from, a) && sameDay(p.to, b)) || { kind: 'custom', fy, from: a, to: b, label: fmtRange(a, b) }
}
const value = computed(() => {
  const a = day(model.value?.from), b = day(model.value?.to)
  if (!a || !b) return null
  const m = match(a, b)
  return { ...m, label: model.value.label || m.label, kind: model.value.kind || m.kind }
})
const isOn = (p) => !!value.value && sameDay(p.from, value.value.from) && sameDay(p.to, value.value.to)

// Panel state: mode, the FY shown in quarter and month modes, and the keyboard cursor.
const MODES = [{ key: 'year', label: 'Year' }, { key: 'quarter', label: 'Quarter' }, { key: 'month', label: 'Month' }]
const modes = computed(() => MODES.filter((m) => props.kinds.includes(m.key)))
const mode = ref('year'), fy = ref(curFy.value), cursor = ref(0)
const kb = ref(false) // the cursor ring shows only while the keyboard is in use
const years = computed(() => {
  const sel = value.value?.fy
  const a = Math.min(curFy.value - props.yearsBack, sel ?? Infinity), b = Math.max(curFy.value + props.yearsAhead, sel ?? -Infinity)
  return Array.from({ length: b - a + 1 }, (_, i) => a + i)
})
const items = computed(() => (mode.value === 'quarter' ? [1, 2, 3, 4].map((q) => period('quarter', fy.value, q))
  : mode.value === 'month' ? Array.from({ length: 12 }, (_, i) => period('month', fy.value, i)) : years.value.map((y) => period('year', y))))
const cols = computed(() => (mode.value === 'month' ? 3 : mode.value === 'quarter' ? 2 : 1))
const fySpan = computed(() => { const [a, b] = fyRange(fy.value, sm()); return fmtRange(a, b) })
const fyOff = (y) => off(period('year', y))
function home() { // cursor on the picked period, else the current one
  const i = items.value.findIndex(isOn)
  cursor.value = i >= 0 ? i : Math.max(0, items.value.findIndex(current))
}
function setMode(k) { mode.value = k; home() }
function stepFy(k) { if (!fyOff(fy.value + k)) { fy.value += k; home() } }

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 300, maxHeight: 420 })
function openPanel() {
  if (props.disabled || open.value) return
  const v = value.value
  mode.value = modes.value.some((m) => m.key === v?.kind) ? v.kind : modes.value[0]?.key || 'year'
  fy.value = v?.fy ?? curFy.value
  home(); kb.value = false
  show()
}
function choose(p) {
  if (off(p)) return
  model.value = { from: toISO(p.from), to: toISO(p.to), label: p.label, kind: p.kind }
  hide()
}
function clear() { model.value = null; hide() }

const presetList = computed(() => {
  if (!props.presets) return []
  const { fy: f, q } = fyQuarter(TODAY, sm())
  const m = fyMonths(f, sm()).findIndex((x) => x.getMonth() === TODAY.getMonth())
  return [
    ['This FY', 'year', () => period('year', f)], ['Last FY', 'year', () => period('year', f - 1)], ['FY to date', 'year', () => period('ytd', f)],
    ['This quarter', 'quarter', () => period('quarter', f, q)], ['Last quarter', 'quarter', () => (q === 1 ? period('quarter', f - 1, 4) : period('quarter', f, q - 1))],
    ['This month', 'month', () => period('month', f, m)], ['Last month', 'month', () => (m === 0 ? period('month', f - 1, 11) : period('month', f, m - 1))],
  ].filter(([, k]) => props.kinds.includes(k)).map(([label, , fn]) => ({ label, p: fn() })).filter((x) => !off(x.p))
})
const hint = (p) => (p.kind === 'ytd' ? fmtRangeShort(p.from, p.to) : p.kind === 'month' ? `${MONTHS[p.from.getMonth()]} ${p.from.getFullYear()}` : p.label)
const presetItems = computed(() => presetList.value.map(({ label, p }) => ({ label, hint: hint(p), on: isOn(p) })))
const foot = computed(() => (value.value ? `${value.value.label} · ${fmtRange(value.value.from, value.value.to)} · ${daysInclusive(value.value.from, value.value.to)} days` : 'Pick a period'))

function onKey(e) {
  if (props.disabled) return
  if (!open.value) {
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); openPanel(); kb.value = true }
    else if ((e.key === 'Backspace' || e.key === 'Delete') && value.value && props.clearable) { e.preventDefault(); clear() }
    return
  }
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -cols.value, ArrowDown: cols.value }[e.key]
  if (step) { e.preventDefault(); kb.value = true; cursor.value = Math.min(items.value.length - 1, Math.max(0, cursor.value + step)) }
  else if ((e.key === 'PageUp' || e.key === 'PageDown') && mode.value !== 'year') { e.preventDefault(); stepFy(e.key === 'PageUp' ? -1 : 1) }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); const p = items.value[cursor.value]; if (p) choose(p) }
  else if (e.key === 'Tab') hide()
}
const CELL = 'relative flex rounded-lg border text-left transition-colors disabled:cursor-not-allowed disabled:opacity-40'
const cellTone = (p, i) => [
  isOn(p) ? 'border-brand-500 bg-brand-500 text-on-brand shadow-sm' : 'border-line bg-surface text-ink hover:border-line-strong hover:bg-surface-2 dark:hover:bg-surface-3',
  kb.value && i === cursor.value && 'ring-2 ring-brand-500/40 ring-offset-1 ring-offset-surface',
]
</script>
<template>
  <div ref="trigger" v-bind="$attrs" role="combobox" :tabindex="disabled ? -1 : 0" aria-haspopup="dialog" :aria-expanded="open" :aria-disabled="disabled || undefined" :aria-invalid="error || undefined"
    :style="width && { width }" @click="open ? hide() : openPanel()" @keydown="onKey"
    :class="[INPUT_SHELL, shellSize(size), 'select-none outline-none', disabled ? 'cursor-not-allowed !bg-surface-2 !shadow-none' : 'cursor-pointer', open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong']">
    <Icon :name="icon" :class="open && '!text-brand-600'" />
    <span v-if="value" class="flex min-w-0 flex-1 items-baseline gap-2">
      <span :class="['shrink-0 font-medium', disabled && 'text-ink-3']">{{ value.label }}</span>
      <span class="num min-w-0 truncate text-[12.5px] text-ink-3">{{ fmtRange(value.from, value.to) }}</span>
    </span>
    <span v-else class="min-w-0 flex-1 truncate text-ink-4">{{ placeholder }}</span>
    <button v-if="value && clearable && !disabled" type="button" tabindex="-1" title="Clear" aria-label="Clear period" class="grid size-5 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5"
      @click.stop="clear"><Icon name="x" /></button>
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="{ ...style, width: 'auto' }" role="dialog" aria-label="Choose a financial period" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" @mousedown.prevent @mousemove="kb = false">
        <div class="flex max-sm:flex-col">
          <div class="w-[312px] select-none max-sm:w-[300px]">
            <div v-if="modes.length > 1" class="border-b border-line px-3 py-2.5"><Segmented :model-value="mode" :items="modes" size="sm" @update:model-value="setMode" /></div>
            <div v-if="mode !== 'year'" class="flex items-center gap-1 px-3 pt-3">
              <button type="button" title="Previous financial year" aria-label="Previous financial year" :disabled="fyOff(fy - 1)" class="grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent [&_svg]:size-4" @click="stepFy(-1)"><Icon name="chevron-left" /></button>
              <div class="min-w-0 flex-1 text-center leading-tight">
                <div class="text-sm font-semibold">{{ name(fy) }}</div>
                <div class="num text-[11.5px] text-ink-3">{{ fySpan }}</div>
              </div>
              <button type="button" title="Next financial year" aria-label="Next financial year" :disabled="fyOff(fy + 1)" class="grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent [&_svg]:size-4" @click="stepFy(1)"><Icon name="chevron-right" /></button>
            </div>
            <div v-if="mode === 'year'" class="flex flex-col gap-1.5 p-3" role="listbox" aria-label="Financial years">
              <button v-for="(p, i) in items" :key="p.label" type="button" role="option" :aria-selected="isOn(p)" :disabled="off(p)" :class="[CELL, 'items-center gap-3 px-3 py-2', cellTone(p, i)]" @click="choose(p)" @mouseenter="cursor = i">
                <span class="w-[60px] shrink-0 text-[13.5px] font-semibold">{{ p.label }}</span>
                <span :class="['num min-w-0 flex-1 truncate text-[12px]', isOn(p) ? 'text-on-brand/80' : 'text-ink-3']">{{ monthSpan(p.from, p.to) }}</span>
                <span v-if="current(p)" :class="['shrink-0 text-[10.5px] font-semibold', isOn(p) ? 'text-on-brand/80' : 'text-brand-700']">Current</span>
              </button>
            </div>
            <div v-else-if="mode === 'quarter'" class="grid grid-cols-2 gap-2 p-3" role="listbox" aria-label="Quarters">
              <button v-for="(p, i) in items" :key="p.label" type="button" role="option" :aria-selected="isOn(p)" :disabled="off(p)" :class="[CELL, 'flex-col items-start px-3 py-2.5', cellTone(p, i)]" @click="choose(p)" @mouseenter="cursor = i">
                <span class="text-[13.5px] font-semibold">Q{{ p.n }}</span>
                <span :class="['num text-[11.5px]', isOn(p) ? 'text-on-brand/80' : 'text-ink-3']">{{ monthSpan(p.from, p.to) }}</span>
                <span v-if="current(p)" :class="['absolute right-2 top-2 text-[10.5px] font-semibold', isOn(p) ? 'text-on-brand/80' : 'text-brand-700']">Current</span>
              </button>
            </div>
            <div v-else class="flex flex-col gap-1.5 p-3" role="listbox" aria-label="Months">
              <div v-for="r in 4" :key="r" class="grid grid-cols-[28px_repeat(3,minmax(0,1fr))] items-center gap-1.5">
                <span class="text-[11px] font-semibold text-ink-4">Q{{ r }}</span>
                <button v-for="(p, j) in items.slice((r - 1) * 3, r * 3)" :key="p.label" type="button" role="option" :aria-selected="isOn(p)" :aria-label="p.label" :disabled="off(p)"
                  :class="[CELL, 'flex-col items-center px-2 py-1.5', cellTone(p, (r - 1) * 3 + j)]" @click="choose(p)" @mouseenter="cursor = (r - 1) * 3 + j">
                  <span class="text-[13px] font-semibold">{{ MONTHS[p.from.getMonth()] }}</span>
                  <span :class="['num text-[10.5px]', isOn(p) ? 'text-on-brand/80' : 'text-ink-4']">{{ p.from.getFullYear() }}</span>
                  <span v-if="current(p) && !isOn(p)" class="absolute right-1.5 top-1.5 size-1.5 rounded-full bg-brand-500" />
                </button>
              </div>
            </div>
          </div>
          <QuickPicks v-if="presetItems.length" title="Presets" :items="presetItems" @pick="(i) => choose(presetList[i].p)" />
        </div>
        <div class="flex flex-wrap items-center gap-1.5 border-t border-line bg-surface-2 px-3 py-2.5 text-[12px]" aria-live="polite">
          <span class="num text-ink-3">{{ foot }}</span>
          <span class="flex-1" />
          <button v-if="value && clearable" type="button" class="rounded-md px-2 py-1 font-medium text-ink-3 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="clear">Clear</button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
