<script setup>
/**
 * Date picker. Type a date (27/04/2026, 27 Apr, today, +7) or pick it from the calendar.
 * v-model is an ISO string: '2026-04-27' (or '2026-04-27T17:00' with `time`); display is always '27 Apr 2026'.
 * <DateInput v-model="due" value="27 Apr 2026" placeholder="Select date..." :time="true" error width="200px" />
 * `time` adds a time list next to the calendar ("Bump in" style fields).
 * Limits: min / max ('today', '+30', '2026-11-09'), disabled-dates (ISO array, { '2026-12-25': 'Christmas Day' } or (date) => boolean | reason)
 * and no-weekends. The calendar, the quick picks and typing all honour them: a typed date outside them is rejected and the previous value kept.
 * quick-picks: false hides the shortcut column; or pass your own [{ label: 'Bump-in', date: '2026-10-19' }]. clearable: false hides the clear button.
 */
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import Icon from './Icon.vue'
import CalendarGrid from './CalendarGrid.vue'
import QuickPicks from './QuickPicks.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { TIMES, TODAY, addDays, dayRules, fmt, fmtLong, fmtShort, parseDate, toISO } from '@/lib/dates'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  value: String, placeholder: { type: String, default: 'Select date...' }, icon: { type: String, default: 'calendar' },
  time: Boolean, error: Boolean, disabled: Boolean, size: String, width: String, min: String, max: String,
  disabledDates: [Array, Object, Function], noWeekends: Boolean, quickPicks: { type: [Boolean, Array], default: true },
  clearable: { type: Boolean, default: true }, weekStartsOn: { type: Number, default: 1 },
})
const model = defineModel({ type: String })

function to12h(t) { // "17:00" -> "5:00 pm"; already 12h stays
  const m = t.match(/^(\d{1,2}):(\d{2})\s*(am|pm)?$/i)
  if (!m) return t
  if (m[3]) return `${+m[1]}:${m[2]} ${m[3].toLowerCase()}`
  const h = +m[1]; return `${h % 12 || 12}:${m[2]} ${h < 12 ? 'am' : 'pm'}`
}
function to24h(t) { // "5:00 pm" -> "17:00"; "17:00" stays
  const m = String(t).match(/^(\d{1,2}):(\d{2})\s*(am|pm)?$/i)
  if (!m) return t
  let h = +m[1] % (m[3] ? 12 : 24)
  if (m[3]?.toLowerCase() === 'pm') h += 12
  return `${String(h).padStart(2, '0')}:${m[2]}`
}
function split(v) { // "27/04/2026 07:30" or "2026-04-27T07:30" -> date + time text
  const iso = String(v || '').match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})/)
  if (iso) return { d: parseDate(iso[1]), t: to12h(iso[2]) }
  const m = String(v || '').match(/^(.*?)(?:,?\s+(\d{1,2}:\d{2}\s*(?:am|pm)?))?$/i)
  return { d: parseDate(m?.[1]), t: to12h(m?.[2] || '') }
}
const init = split(model.value ?? props.value)
const date = ref(init.d)
const timeVal = ref(init.t)
const text = ref('')
const display = () => (date.value ? fmt(date.value) + (props.time && timeVal.value ? `, ${timeVal.value}` : '') : '')
const syncText = () => (text.value = display())
syncText()
const current = () => (date.value ? toISO(date.value) + (props.time && timeVal.value ? 'T' + to24h(timeVal.value) : '') : '')
const apply = (v) => { const s = split(v); date.value = s.d; timeVal.value = s.t; syncText() }
watch(() => props.value, apply)
watch(model, (v) => { if ((v || '') !== current()) apply(v) }) // programmatic changes (e.g. a form computing a default)
const emitVal = () => { syncText(); const v = current(); if (v !== (model.value || '')) model.value = v }

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: props.time ? 596 : 464, maxHeight: 400 })
const minD = computed(() => parseDate(props.min)), maxD = computed(() => parseDate(props.max))
const rule = computed(() => dayRules({ min: props.min, max: props.max, disabled: props.disabledDates, noWeekends: props.noWeekends }))
const input = ref(null)
const timeList = ref(null)
async function openCal() { if (props.disabled) return; await show(); if (props.time) nextTick(() => (timeList.value?.querySelector('[data-on="true"]') || timeList.value?.querySelector('[data-t="8:00 am"]'))?.scrollIntoView({ block: props.time && timeVal.value ? 'center' : 'start' })) }
function pick(d) { date.value = d; emitVal(); if (!props.time) hide() }
// First allowed day from today (or the earliest allowed date), for picking a time before a day.
function firstAllowed() { let d = minD.value && minD.value > TODAY ? minD.value : TODAY; for (let i = 0; i < 400 && rule.value(d); i++) d = addDays(d, 1); return rule.value(d) ? null : d }
function pickTime(t) { timeVal.value = t; if (!date.value) date.value = firstAllowed(); emitVal(); hide() }
function clear() { date.value = null; timeVal.value = ''; emitVal() }

// What the box holds while it differs from the value: null (nothing typed), empty, unknown, off (a date the limits reject) or ok.
const typed = computed(() => {
  const t = text.value.trim()
  if (t === display()) return null
  if (!t) return { kind: 'empty' }
  const s = split(t)
  if (!s.d) return { kind: 'unknown' }
  const why = rule.value(s.d)
  return why ? { kind: 'off', d: s.d, why } : { kind: 'ok', d: s.d, t: s.t }
})
const flash = ref(false) // a short error flash after a rejected date is reverted on blur
let flashTimer
onBeforeUnmount(() => clearTimeout(flashTimer))
const bad = computed(() => typed.value?.kind === 'off' || flash.value)
function commitTyped() { // true when the text was used (or there was nothing to use)
  const ty = typed.value
  if (!ty) return true
  if (ty.kind === 'empty') { clear(); return true }
  if (ty.kind === 'ok') { date.value = ty.d; if (ty.t) timeVal.value = ty.t; emitVal(); return true }
  return false
}
function revert() { syncText(); flash.value = true; clearTimeout(flashTimer); flashTimer = setTimeout(() => (flash.value = false), 1600) }
function onEnter() { // a rejected date keeps the panel open, with the reason in the footer
  if (commitTyped()) return hide()
  if (typed.value?.kind === 'unknown') { revert(); hide() }
}
function onLeave() { if (!commitTyped()) revert() }
function onTab() { onLeave(); hide() }

// Quick picks shown in a column beside the calendar: forward-looking by default, backward-looking when future dates are not allowed.
// Any pick the limits rule out is left out; with none left the column is hidden.
const nextMonday = () => { const d = addDays(TODAY, 1); return addDays(d, (8 - d.getDay()) % 7) }
const lastMonday = () => addDays(TODAY, -(((TODAY.getDay() + 6) % 7) || 7))
const endOfMonth = () => new Date(TODAY.getFullYear(), TODAY.getMonth() + 1, 0)
const FUTURE = [
  ['Today', () => TODAY], ['Tomorrow', () => addDays(TODAY, 1)], ['Next Monday', nextMonday], ['In a week', () => addDays(TODAY, 7)],
  ['In 2 weeks', () => addDays(TODAY, 14)], ['End of month', endOfMonth], ['In a month', () => new Date(TODAY.getFullYear(), TODAY.getMonth() + 1, TODAY.getDate())],
]
const PAST = [
  ['Today', () => TODAY], ['Yesterday', () => addDays(TODAY, -1)], ['Last Monday', lastMonday], ['A week ago', () => addDays(TODAY, -7)],
  ['2 weeks ago', () => addDays(TODAY, -14)], ['Start of month', () => new Date(TODAY.getFullYear(), TODAY.getMonth(), 1)], ['A month ago', () => new Date(TODAY.getFullYear(), TODAY.getMonth() - 1, TODAY.getDate())],
]
const quickList = computed(() => {
  if (props.quickPicks === false) return []
  const src = Array.isArray(props.quickPicks) ? props.quickPicks.map((q) => [q.label, () => parseDate(q.date)]) : maxD.value && maxD.value <= TODAY ? PAST : FUTURE
  return src.map(([label, f]) => ({ label, d: f() })).filter((q) => q.d && !rule.value(q.d))
})
const isSame = (d) => !!date.value && fmt(date.value) === fmt(d)
const quickItems = computed(() => quickList.value.map((q) => ({ label: q.label, hint: fmtShort(q.d), on: isSame(q.d) })))
const longLabel = computed(() => (date.value ? fmtLong(date.value) : ''))
const foot = computed(() => {
  const ty = typed.value
  if (ty?.kind === 'off') return { bad: true, text: `${fmt(ty.d)}: ${ty.why}` }
  if (ty?.kind === 'ok') return { text: `Enter to pick ${fmtLong(ty.d)}${ty.t ? `, ${ty.t}` : ''}` }
  if (ty?.kind === 'empty' && date.value) return { text: 'Enter to clear the date' }
  return { text: date.value ? fmtLong(date.value) + (props.time && timeVal.value ? `, ${timeVal.value}` : '') : props.time ? 'Pick a day and a time' : 'Pick a day' }
})
</script>
<template>
  <div ref="trigger" v-bind="$attrs" :style="width && { width }" @click="openCal"
    :class="[INPUT_SHELL, shellSize(size), 'cursor-text', bad ? 'border-red-300 focus-within:!border-red-400 dark:border-red-500/40 dark:focus-within:!border-red-500/60' : open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', disabled && '!bg-surface-2 !shadow-none']">
    <Icon :name="icon" :class="open && '!text-brand-600'" />
    <input ref="input" v-model="text" :placeholder="placeholder" :disabled="disabled" :title="longLabel"
      role="combobox" aria-haspopup="dialog" :aria-expanded="open" :aria-invalid="bad || error || undefined"
      class="min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4 disabled:cursor-not-allowed"
      @focus="openCal" @keydown.enter.prevent="onEnter" @keydown.esc="hide()" @keydown.tab="onTab" @blur="onLeave" />
    <button v-if="date && !disabled && clearable" type="button" tabindex="-1" title="Clear" aria-label="Clear date" class="grid size-5 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5"
      @click.stop="clear"><Icon name="x" /></button>
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="{ ...style, width: 'auto' }" role="dialog" aria-label="Choose a date" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" @mousedown="(e) => e.target.tagName !== 'SELECT' && e.preventDefault()">
        <div class="flex max-sm:flex-col">
          <CalendarGrid :selected="date" :min="minD" :max="maxD" :disabled-date="rule" :focus-date="typed?.d" :week-starts-on="weekStartsOn" @pick="pick" />
          <QuickPicks v-if="quickItems.length" :items="quickItems" @pick="(i) => pick(quickList[i].d)" />
          <div v-if="time" class="flex w-[132px] flex-col border-l border-line max-sm:w-0 max-sm:min-w-full max-sm:border-l-0 max-sm:border-t">
            <div class="border-b border-line px-3 py-2.5 text-xs font-semibold text-ink-3">Time</div>
            <div ref="timeList" class="h-[268px] overflow-y-auto p-1.5 max-sm:h-[132px]">
              <button v-for="t in TIMES" :key="t" type="button" :data-on="t === timeVal" :data-t="t" @click="pickTime(t)"
                :class="['num block w-full rounded-md px-2.5 py-1.5 text-left text-[13px]', t === timeVal ? 'bg-brand-500 font-semibold text-on-brand' : 'text-ink-2 hover:bg-surface-3']">{{ t }}</button>
            </div>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-1.5 border-t border-line bg-surface-2 px-3 py-2.5 text-[12px]" aria-live="polite">
          <span v-if="foot.bad" class="flex items-center gap-1 font-medium text-red-700 dark:text-red-300 [&_svg]:size-3.5"><Icon name="alert-circle" />{{ foot.text }}</span>
          <span v-else class="text-ink-3">{{ foot.text }}</span>
          <span class="flex-1" />
          <button v-if="date && clearable" type="button" class="rounded-md px-2 py-1 font-medium text-ink-3 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="clear(); hide()">Clear</button>
          <span class="text-[11.5px] text-ink-4 max-sm:hidden">or type 27/04, +7, today</span>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
