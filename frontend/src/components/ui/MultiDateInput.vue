<script setup>
/**
 * Several separate days in one field (install days, leave days, site visits). Click days on the calendar to add or remove them.
 * v-model is an array of ISO dates, always sorted: ['2026-10-19', '2026-10-20'] ([] when empty).
 * <MultiDateInput v-model="days" :max-count="5" no-weekends placeholder="Select days..." />
 * min / max ('today', ISO), disabled-dates (ISO array, { iso: 'Label' } or (date) => boolean | reason) and no-weekends limit the days that
 * can be added. The field shows the first `chips` days as removable chips, then "+3 more".
 * Keyboard: arrows move, Enter or Space adds or removes the day, Esc closes, Backspace removes the last day.
 */
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
import CalendarGrid from './CalendarGrid.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { TODAY, addDays, addMonths, dayRules, endOfMonth, fmt, fmtLong, fmtShort, parseAny, parseDate, toISO } from '@/lib/dates'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  placeholder: { type: String, default: 'Select dates...' }, icon: { type: String, default: 'calendar-check' },
  min: String, max: String, disabledDates: [Array, Object, Function], noWeekends: Boolean, maxCount: Number,
  chips: { type: Number, default: 3 }, weekStartsOn: { type: Number, default: 1 },
  error: Boolean, disabled: Boolean, clearable: { type: Boolean, default: true }, size: String, width: String,
})
const model = defineModel({ type: Array })

const day = (s) => { const d = parseAny(s); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }
const list = computed(() => [...new Set((model.value || []).map((s) => toISO(day(s))).filter(Boolean))].sort())
const picked = computed(() => new Set(list.value))
const full = computed(() => !!props.maxCount && list.value.length >= props.maxCount)
const lo = computed(() => parseDate(props.min)), hi = computed(() => parseDate(props.max))
const base = computed(() => dayRules({ min: props.min, max: props.max, disabled: props.disabledDates, noWeekends: props.noWeekends }))
// Picked days can always be removed; new ones must pass the limits and the count.
const limit = (d) => (picked.value.has(toISO(d)) ? '' : base.value(d) || (full.value ? `Up to ${props.maxCount} days` : ''))
function toggle(d) {
  const iso = toISO(d)
  if (picked.value.has(iso)) model.value = list.value.filter((x) => x !== iso)
  else if (!limit(d)) model.value = [...list.value, iso].sort()
}
const remove = (iso) => (model.value = list.value.filter((x) => x !== iso))
const clear = () => (model.value = [])

const sameYear = computed(() => list.value.every((s) => s.startsWith(String(TODAY.getFullYear()))))
const chipText = (iso) => (sameYear.value ? fmtShort(day(iso)) : fmt(day(iso)))
const shown = computed(() => list.value.slice(0, Math.max(1, props.chips)))
const more = computed(() => list.value.length - shown.value.length)
const countText = computed(() => {
  const n = list.value.length
  if (props.maxCount) return `${n} of ${props.maxCount} days` + (full.value ? ', limit reached' : '')
  return n ? `${n} ${n === 1 ? 'day' : 'days'} selected` : 'No days selected'
})

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 464, maxHeight: 420 })
const cursor = ref(null)
const kb = ref(false) // the cursor ring shows only while the keyboard is in use
const clampDay = (d) => (lo.value && d < lo.value ? lo.value : hi.value && d > hi.value ? hi.value : d)
function openPanel() {
  if (props.disabled || open.value) return
  cursor.value = list.value.length ? day(list.value[0]) : clampDay(TODAY); kb.value = false
  show()
}
function onKey(e) {
  if (props.disabled) return
  if (!open.value) {
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); openPanel(); kb.value = true }
    else if ((e.key === 'Backspace' || e.key === 'Delete') && list.value.length) { e.preventDefault(); remove(list.value[list.value.length - 1]) }
    return
  }
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key]
  if (step || e.key === 'PageUp' || e.key === 'PageDown') {
    e.preventDefault(); kb.value = true
    const c = cursor.value || TODAY
    if (step) cursor.value = addDays(c, step)
    else { const m = addMonths(c, e.key === 'PageUp' ? -1 : 1); cursor.value = new Date(m.getFullYear(), m.getMonth(), Math.min(c.getDate(), endOfMonth(m).getDate())) }
  } else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (cursor.value) toggle(cursor.value) }
  else if (e.key === 'Tab') hide()
}
</script>
<template>
  <div ref="trigger" v-bind="$attrs" role="combobox" :tabindex="disabled ? -1 : 0" aria-haspopup="dialog" :aria-expanded="open" :aria-disabled="disabled || undefined" :aria-invalid="error || undefined"
    :style="width && { width }" @click="open ? hide() : openPanel()" @keydown="onKey"
    :class="[INPUT_SHELL, shellSize(size), 'select-none outline-none', disabled ? 'cursor-not-allowed !bg-surface-2 !shadow-none' : 'cursor-pointer', open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong']">
    <Icon :name="icon" :class="['shrink-0', open && '!text-brand-600']" />
    <span class="flex min-w-0 flex-1 flex-wrap items-center gap-1 py-1">
      <span v-if="!list.length" class="truncate text-ink-4">{{ placeholder }}</span>
      <span v-for="iso in shown" :key="iso" :title="fmtLong(day(iso))"
        :class="['num inline-flex h-6 items-center gap-0.5 whitespace-nowrap rounded-md bg-surface-3 pl-2 text-[12.5px] font-medium text-ink-2', disabled ? 'pr-2' : 'pr-0.5']">
        {{ chipText(iso) }}
        <button v-if="!disabled" type="button" tabindex="-1" :aria-label="`Remove ${fmtLong(day(iso))}`" class="grid size-5 place-items-center rounded text-ink-4 hover:bg-line hover:text-ink [&_svg]:!size-3"
          @click.stop="remove(iso)"><Icon name="x" /></button>
      </span>
      <span v-if="more > 0" :title="list.slice(shown.length).map((s) => fmtLong(day(s))).join(', ')" class="inline-flex h-6 items-center whitespace-nowrap rounded-md border border-dashed border-line-strong px-2 text-[12.5px] font-medium text-ink-3">+{{ more }} more</span>
    </span>
    <button v-if="list.length && clearable && !disabled" type="button" tabindex="-1" title="Clear all" aria-label="Clear all dates" class="grid size-5 shrink-0 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5"
      @click.stop="clear"><Icon name="x" /></button>
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="{ ...style, width: 'auto' }" role="dialog" aria-label="Choose dates" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" @mousedown="(e) => e.target.tagName !== 'SELECT' && e.preventDefault()" @mousemove="kb = false">
        <div class="flex">
          <CalendarGrid :selected-dates="list" :focus-date="kb ? cursor : null" :min="lo" :max="hi" :disabled-date="limit" :week-starts-on="weekStartsOn" @pick="toggle" />
          <div class="flex w-[192px] shrink-0 flex-col border-l border-line bg-surface-2/60 max-sm:hidden">
            <div class="flex items-center border-b border-line px-3 py-2.5 text-xs font-semibold text-ink-3">Selected<span class="num ml-auto font-medium text-ink-4">{{ list.length }}</span></div>
            <div class="flex max-h-[278px] flex-col gap-0.5 overflow-y-auto p-1.5">
              <div v-for="iso in list" :key="iso" class="flex items-center gap-2 rounded-md py-1 pl-2.5 pr-1 text-[12.5px] font-medium text-ink-2 hover:bg-surface hover:shadow-xs dark:hover:bg-surface-3">
                <span class="num min-w-0 flex-1 truncate">{{ fmtLong(day(iso)) }}</span>
                <button type="button" :aria-label="`Remove ${fmtLong(day(iso))}`" title="Remove" class="grid size-6 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:size-3.5" @click="remove(iso)"><Icon name="x" /></button>
              </div>
              <p v-if="!list.length" class="px-2.5 py-2 text-[12px] leading-[17px] text-ink-4">Click days on the calendar to add them. Click a day again to remove it.</p>
            </div>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-1.5 border-t border-line bg-surface-2 px-3 py-2.5 text-[12px]" aria-live="polite">
          <span :class="full ? 'font-medium text-amber-700 dark:text-amber-300' : 'text-ink-3'">{{ countText }}</span>
          <span class="flex-1" />
          <button v-if="list.length && clearable" type="button" class="rounded-md px-2 py-1 font-medium text-ink-3 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="clear">Clear</button>
          <button type="button" class="rounded-md bg-brand-500 px-2.5 py-1 font-semibold text-on-brand hover:bg-brand-600" @click="hide">Done</button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
