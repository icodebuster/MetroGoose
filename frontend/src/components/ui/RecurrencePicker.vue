<script setup>
/**
 * How often something repeats: a site meeting every second Tuesday, a monthly invoice run, a yearly show.
 * <RecurrencePicker v-model="rule" start="2026-10-20" />     <RecurrencePicker v-model="rule" :start="meeting.date" compact />
 * v-model is a rule object (null reads as "does not repeat"). Every change emits a complete new one:
 *   { freq: 'none' | 'daily' | 'weekly' | 'monthly' | 'yearly', interval: 2, byDay: ['tue'],
 *     monthly: { mode: 'day', day: 15 } or { mode: 'weekday', nth: 2, weekday: 'tue' }   (nth 1-4, or -1 for the last)
 *     end: { type: 'never' } or { type: 'on', date: '2027-06-30' } or { type: 'after', count: 10 } }
 * start: ISO date of the first occurrence (default today). It anchors the rule: the default weekday and day of the month,
 *   the week a fortnight counts from, and the day and month of a yearly rule.
 * Under the controls it prints the rule as a sentence ("Every second Tuesday until 30 June 2027") and the first `preview` dates (default 4, 0 hides them).
 *   A day a month does not have (the 31st, 29 February) falls on that month's last day.
 * compact: a field-sized button showing the sentence, which opens the same editor in a Popover (Esc, the x or a click outside closes it; changes apply as they are made).
 *   The editor scrolls inside the popover when the screen is short. plain: the editor without its border, for your own panel.
 * size="sm", error, disabled and width work as on SelectInput (size applies to the compact button). label: accessible name (default "Repeat").
 * Keys: arrow keys move between the choices of a group, Space toggles a weekday. Exposes focus().
 * The logic is in recurrence.js beside this file, for use without the control: describeRule(rule, start), nextOccurrences(rule, start, n),
 *   countOccurrences, normalizeRule, ruleNote and ruleProblem.
 */
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import DateInput from './DateInput.vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
import NumberInput from './NumberInput.vue'
import Popover from './Popover.vue'
import Radio from './Radio.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { reflow } from './comboLookup'
import { currentZoom } from '@/lib/display'
import { DOW_SHORT, MONTHS_LONG, TODAY, fmtLong, parseAny, toISO } from '@/lib/dates'
import { NTHS, NTH_NAMES, WEEKDAYS, WEEKDAY_NAMES, addMonthsClamped, countOccurrences, describeRule, nextOccurrences, normalizeRule, ruleNote, ruleProblem } from './recurrence'

const props = defineProps({
  start: String,
  compact: Boolean,
  plain: Boolean,
  preview: { type: Number, default: 4 },
  label: { type: String, default: 'Repeat' },
  disabled: Boolean,
  error: Boolean,
  size: String,
  width: String,
})
const model = defineModel({ type: Object, default: null })
const root = ref(null), editor = ref(null), button = ref(null)

const startD = computed(() => { const d = parseAny(props.start); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : TODAY })
// The parent owns v-model, so the control works from its own normalized copy and builds every change from that, never from model.value.
const rule = ref(normalizeRule(model.value, startD.value))
watch([model, startD], () => (rule.value = normalizeRule(model.value, startD.value)), { deep: true })
function patch(p) {
  if (props.disabled) return
  const next = normalizeRule({ ...rule.value, ...p }, startD.value)
  rule.value = next
  model.value = next
}
/** A rule from the editor inside the compact popover. The editor may have grown or shrunk, so the popover is placed again. */
function take(v) { rule.value = normalizeRule(v, startD.value); model.value = v; reflow() }

// compact: the popover hangs off the button, above or below it. The editor is capped to the taller of those two gaps and
// scrolls inside it, so the panel never runs off the screen (a phone, a button in the middle of the page).
const room = ref(480)
function measure() {
  const el = button.value
  if (!el) return
  const z = currentZoom(), b = el.getBoundingClientRect(), vh = window.innerHeight / z
  const next = Math.max(180, Math.round(Math.max(vh - b.bottom / z, b.top / z)) - 112) // 112: the popover's header, padding and margins
  if (next !== room.value) { room.value = next; reflow() }
}
function onOpen(v) {
  window.removeEventListener('scroll', measure, true)
  window.removeEventListener('resize', measure)
  if (!v) return
  measure()
  window.addEventListener('scroll', measure, true)
  window.addEventListener('resize', measure)
  later(() => editor.value?.focus())
}
onBeforeUnmount(() => onOpen(false))

const FREQ = [{ key: 'none', label: 'Never' }, { key: 'daily', label: 'Daily' }, { key: 'weekly', label: 'Weekly' }, { key: 'monthly', label: 'Monthly' }, { key: 'yearly', label: 'Yearly' }]
const ENDS = [{ key: 'never', label: 'Never' }, { key: 'on', label: 'On a date' }, { key: 'after', label: 'After' }]
const UNIT = { daily: ['day', 'days'], weekly: ['week', 'weeks'], monthly: ['month', 'months'], yearly: ['year', 'years'] }

// Number boxes hold null while they are being retyped; the rule keeps its last good number until a new one is in.
const every = ref(rule.value.interval)
watch(() => rule.value.interval, (v) => { if (every.value != null && every.value !== v) every.value = v })
watch(every, (v) => { if (v != null && v >= 1 && v !== rule.value.interval) patch({ interval: v }) })
const count = ref(rule.value.end.type === 'after' ? rule.value.end.count : 10)
const until = ref(rule.value.end.type === 'on' ? rule.value.end.date : '')
watch(() => rule.value.end, (e) => {
  if (e.type === 'after' && count.value != null && count.value !== e.count) count.value = e.count
  if (e.type === 'on' && e.date) until.value = e.date
})
watch(count, (v) => { if (v != null && v >= 1 && rule.value.end.type === 'after' && v !== rule.value.end.count) patch({ end: { type: 'after', count: v } }) })
function setEnd(type) {
  if (type === 'on') patch({ end: { type, date: until.value || toISO(addMonthsClamped(startD.value, 3)) } })
  else if (type === 'after') patch({ end: { type, count: count.value || 10 } })
  else patch({ end: { type: 'never' } })
}

function toggleDay(k) {
  const days = rule.value.byDay
  if (days.includes(k) && days.length === 1) return // one day always stays on
  patch({ byDay: days.includes(k) ? days.filter((x) => x !== k) : [...days, k] })
}
// The monthly choice keeps both of its settings, so switching between "day 15" and "the second Tuesday" loses neither.
const kept = reactive({ day: null, nth: null, weekday: null })
const month = computed(() => {
  const m = rule.value.monthly
  const other = normalizeRule({ monthly: { mode: m.mode === 'day' ? 'weekday' : 'day' } }, startD.value).monthly
  return { mode: m.mode, day: m.day ?? kept.day ?? other.day, nth: m.nth ?? kept.nth ?? other.nth, weekday: m.weekday ?? kept.weekday ?? other.weekday }
})
function setMonthly(p) {
  const v = { ...month.value, ...p }
  Object.assign(kept, { day: v.day, nth: v.nth, weekday: v.weekday })
  patch({ monthly: v.mode === 'day' ? { mode: 'day', day: v.day } : { mode: 'weekday', nth: v.nth, weekday: v.weekday } })
}
/** Arrow keys walk a radio group and pick as they go. */
function radioKey(e) {
  const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]
  if (!step) return
  const all = [...e.currentTarget.closest('[role="radiogroup"]').querySelectorAll('[role="radio"]:not(:disabled)')]
  const next = all[(all.indexOf(e.currentTarget) + step + all.length) % all.length]
  e.preventDefault()
  next?.focus()
  next?.click()
}

const sentence = computed(() => describeRule(rule.value, startD.value))
const note = computed(() => ruleNote(rule.value, startD.value))
const problem = computed(() => ruleProblem(rule.value, startD.value))
const dates = computed(() => (props.preview > 0 && !problem.value ? nextOccurrences(rule.value, startD.value, props.preview) : []))
const datesLabel = computed(() => {
  const total = countOccurrences(rule.value, startD.value), n = dates.value.length
  if (rule.value.freq === 'none') return 'Only on'
  if (total === Infinity) return 'Next dates'
  return total > n ? `First ${n} of ${total} dates` : total === 1 ? 'Only date' : `All ${total} dates`
})
const later = (fn) => setTimeout(fn, 0)
const focus = () => (props.compact ? button.value : root.value?.querySelector('[role="radio"][aria-checked="true"]'))?.focus()
defineExpose({ focus })

const RED = 'border-red-300 dark:border-red-500/40'
const ROW = 'grid grid-cols-1 gap-x-4 gap-y-1.5 @md:grid-cols-[72px_minmax(0,1fr)]'
const LABEL = 'text-[12.5px] font-semibold text-ink-3 @md:pt-[7px]'
const PILL = 'inline-flex h-8 items-center justify-center gap-2 rounded-lg border px-3 text-[13px] font-semibold transition-colors focus-visible:focus-ring disabled:cursor-not-allowed disabled:opacity-60 motion-reduce:transition-none'
const ON = 'border-brand-500 bg-brand-50 text-brand-700'
const OFF = 'border-line-strong bg-surface text-ink-2 hover:bg-surface-2 hover:text-ink dark:hover:bg-surface-3'
const DAYS = Array.from({ length: 31 }, (_, i) => i + 1)
</script>
<template>
  <Popover v-if="compact" :title="label" closable width="380px" :class="['!flex min-w-0', !width && 'w-full']" :style="width && { width }" @update:open="onOpen">
    <template #trigger>
      <button ref="button" type="button" :disabled="disabled" data-recurrence-trigger :aria-label="`${label}: ${sentence}`" :aria-invalid="error || undefined"
        :class="[INPUT_SHELL, shellSize(size), 'cursor-pointer text-left', error || problem ? RED : 'border-line-strong', disabled && '!cursor-not-allowed !bg-surface-2 !shadow-none text-ink-3']">
        <Icon name="repeat" /><span class="min-w-0 flex-1 truncate">{{ sentence }}</span><Icon name="chevrons-up-down" class="!size-4" />
      </button>
    </template>
    <div class="-m-4 overflow-y-auto overscroll-contain p-4" :style="{ maxHeight: room + 'px' }" data-recurrence-scroll>
      <RecurrencePicker ref="editor" plain :model-value="rule" :start="start" :preview="preview" :label="label" @update:model-value="take" />
    </div>
  </Popover>

  <div v-else ref="root" role="group" :aria-label="label" :aria-disabled="disabled || undefined" :style="width && { width }" data-recurrence
    :class="['@container relative min-w-0 text-[13.5px] text-ink-2', !plain && ['rounded-[10px] border p-4', error ? RED : 'border-line', disabled ? 'bg-surface-2' : 'bg-surface']]">
    <div class="flex flex-col gap-3.5">
      <div :class="ROW">
        <div :class="LABEL">Repeats</div>
        <div role="radiogroup" aria-label="Repeats" class="flex flex-wrap gap-1.5" data-freq>
          <button v-for="f in FREQ" :key="f.key" type="button" role="radio" :aria-checked="rule.freq === f.key" :tabindex="rule.freq === f.key ? 0 : -1" :disabled="disabled" :data-key="f.key"
            :class="[PILL, rule.freq === f.key ? ON : OFF]" @click="patch({ freq: f.key })" @keydown="radioKey">{{ f.label }}</button>
        </div>
      </div>

      <template v-if="rule.freq !== 'none'">
        <div :class="ROW">
          <div :class="LABEL">Every</div>
          <div class="flex flex-wrap items-center gap-2" @focusout="every == null && (every = rule.interval)">
            <NumberInput v-model="every" :min="1" :max="99" size="sm" width="116px" :disabled="disabled" aria-label="Repeat every" data-every />
            <span>{{ UNIT[rule.freq][rule.interval === 1 ? 0 : 1] }}</span>
          </div>
        </div>

        <div v-if="rule.freq === 'weekly'" :class="ROW">
          <div :class="LABEL">On</div>
          <div role="group" aria-label="Days of the week" class="flex flex-wrap gap-1.5" data-days>
            <button v-for="(k, i) in WEEKDAYS" :key="k" type="button" :aria-pressed="rule.byDay.includes(k)" :aria-label="WEEKDAY_NAMES[i]" :disabled="disabled" :data-key="k"
              :title="rule.byDay.includes(k) && rule.byDay.length === 1 ? `${WEEKDAY_NAMES[i]}: one day always stays on` : WEEKDAY_NAMES[i]"
              :class="[PILL, '!w-8 !rounded-full !px-0 !text-[12.5px]', rule.byDay.includes(k) ? 'border-brand-500 bg-brand-500 text-on-brand' : OFF]" @click="toggleDay(k)">{{ DOW_SHORT[i] }}</button>
          </div>
        </div>
        <div v-else-if="rule.freq === 'monthly'" :class="ROW">
          <div :class="LABEL">On</div>
          <div role="radiogroup" aria-label="Which day of the month" class="flex flex-col gap-2" data-monthly>
            <div class="flex flex-wrap items-center gap-2">
              <button type="button" role="radio" :aria-checked="month.mode === 'day'" :tabindex="month.mode === 'day' ? 0 : -1" :disabled="disabled" data-key="day"
                :class="[PILL, '!border-transparent !px-1 !font-medium text-ink-2']" @click="setMonthly({ mode: 'day' })" @keydown="radioKey"><Radio :checked="month.mode === 'day'" />Day</button>
              <SelectMenu aria-label="Day of the month" :disabled="disabled" :model-value="month.day" :options="DAYS" data-day class="num" @change="(v) => setMonthly({ mode: 'day', day: v })" />
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button type="button" role="radio" :aria-checked="month.mode === 'weekday'" :tabindex="month.mode === 'weekday' ? 0 : -1" :disabled="disabled" data-key="weekday"
                :class="[PILL, '!border-transparent !px-1 !font-medium text-ink-2']" @click="setMonthly({ mode: 'weekday' })" @keydown="radioKey"><Radio :checked="month.mode === 'weekday'" />The</button>
              <SelectMenu aria-label="Which one in the month" :disabled="disabled" :model-value="month.nth" :options="NTHS.map((n) => ({ value: n, label: NTH_NAMES[n] }))" data-nth @change="(v) => setMonthly({ mode: 'weekday', nth: v })" />
              <SelectMenu aria-label="Weekday" :disabled="disabled" :model-value="month.weekday" :options="WEEKDAYS.map((k, i) => ({ value: k, label: WEEKDAY_NAMES[i] }))" data-weekday @change="(v) => setMonthly({ mode: 'weekday', weekday: v })" />
            </div>
          </div>
        </div>
        <div v-else-if="rule.freq === 'yearly'" :class="ROW">
          <div :class="LABEL">On</div>
          <div class="flex min-h-8 flex-wrap items-center gap-x-1.5"><b class="font-semibold text-ink">{{ startD.getDate() }} {{ MONTHS_LONG[startD.getMonth()] }}</b><span class="text-ink-3">(the start date)</span></div>
        </div>

        <div :class="ROW">
          <div :class="LABEL">Ends</div>
          <div class="flex min-w-0 flex-col items-start gap-2">
            <div role="radiogroup" aria-label="Ends" class="flex flex-wrap gap-1.5" data-ends>
              <button v-for="e in ENDS" :key="e.key" type="button" role="radio" :aria-checked="rule.end.type === e.key" :tabindex="rule.end.type === e.key ? 0 : -1" :disabled="disabled" :data-key="e.key"
                :class="[PILL, rule.end.type === e.key ? ON : OFF]" @click="setEnd(e.key)" @keydown="radioKey">{{ e.label }}</button>
            </div>
            <label v-if="rule.end.type === 'on'" class="block max-w-full">
              <span class="sr-only">End date</span>
              <DateInput :model-value="rule.end.date" size="sm" width="190px" :min="toISO(startD)" :quick-picks="false" :clearable="false" :disabled="disabled"
                :error="!!problem" placeholder="End date" data-until @update:model-value="(v) => patch({ end: { type: 'on', date: v } })" />
            </label>
            <div v-else-if="rule.end.type === 'after'" class="flex flex-wrap items-center gap-2" @focusout="count == null && (count = rule.end.count)">
              <NumberInput v-model="count" :min="1" :max="999" size="sm" width="116px" :disabled="disabled" aria-label="Number of times" data-count />
              <span>{{ rule.end.count === 1 ? 'time' : 'times' }}</span>
            </div>
          </div>
        </div>
      </template>
    </div>

    <div class="mt-4 border-t border-line pt-3" data-summary>
      <p class="flex items-start gap-2 font-semibold text-ink" aria-live="polite"><Icon name="repeat" class="mt-0.5 !size-4 text-ink-4" /><span class="min-w-0" data-sentence>{{ sentence }}</span></p>
      <p v-if="note" class="ml-6 mt-0.5 text-[12.5px] text-ink-3" data-note>{{ note }}</p>
      <p v-if="problem" role="alert" class="ml-6 mt-1 text-[12.5px] font-medium text-red-700 dark:text-red-300" data-problem>{{ problem }}</p>
      <div v-else-if="dates.length" class="ml-6 mt-2">
        <div class="text-[12px] text-ink-3">{{ datesLabel }}</div>
        <ul class="mt-1 flex flex-wrap gap-1.5" data-dates>
          <li v-for="d in dates" :key="+d" class="num rounded-md border border-line bg-surface-2 px-2 py-0.5 text-[12.5px] text-ink-2">{{ fmtLong(d) }}</li>
        </ul>
      </div>
    </div>
  </div>
</template>
