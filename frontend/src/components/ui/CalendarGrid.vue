<script setup>
/**
 * Month calendar used inside the date pickers.
 * Single: :selected (Date). Range: :range-start / :range-end, plus :hover for the preview (it runs both ways). Several days: :selected-dates (Dates or ISO).
 * Emits 'pick' (Date) for each click on an allowed day and 'hover' (Date or null) as the pointer moves.
 * <CalendarGrid :selected="day" :min="minD" :max="maxD" :disabled-date="(d) => d.getDay() === 0 && 'Closed on Sundays'" @pick="(d) => (day = d)" />
 * disabled-date: (date) => false | true | reason (the reason is the day's tooltip). week-starts-on: 1 Monday (default) or 0 Sunday.
 * v-model:view (optional) is the month shown. nav: both (default) | prev | next | none hides header arrows when two grids sit side by side.
 * focus-date draws the keyboard cursor on that day (the grid follows it unless view is controlled). hide-outside leaves days of the
 * months before and after blank (for two grids side by side).
 */
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
import { DOW_SHORT, MONTHS_LONG, TODAY, addDays, addMonths, fmtLong, parseAny, sameDay, toISO } from '@/lib/dates'
const props = defineProps({
  selected: Date, rangeStart: Date, rangeEnd: Date, hover: Date, min: Date, max: Date,
  selectedDates: Array, disabledDate: Function, weekStartsOn: { type: Number, default: 1 },
  view: Date, nav: { type: String, default: 'both' }, focusDate: Date, hideOutside: Boolean,
})
const emit = defineEmits(['pick', 'hover', 'update:view'])
const first = (d) => new Date(d.getFullYear(), d.getMonth(), 1)
// Opens on the selection; with nothing picked, on today, or on the nearest month the limits allow.
const anchor = () => {
  const s = props.selected || props.rangeStart || (props.selectedDates?.length ? parseAny(props.selectedDates[0]) : null)
  if (s) return s
  if (props.max && props.max < TODAY) return props.max
  if (props.min && props.min > TODAY) return props.min
  return TODAY
}
const local = ref(first(props.view || anchor()))
const month = computed({ get: () => (props.view ? first(props.view) : local.value), set: (v) => { local.value = v; emit('update:view', v) } })
watch(() => props.selected, (d) => { if (d) month.value = first(d) })
watch(() => props.focusDate, (d) => { if (d && !props.view && (d.getMonth() !== month.value.getMonth() || d.getFullYear() !== month.value.getFullYear())) month.value = first(d) })

const dow = computed(() => (props.weekStartsOn === 0 ? ['Su', ...DOW_SHORT.slice(0, 6)] : DOW_SHORT))
const yearOpts = computed(() => {
  const y = month.value.getFullYear(), t = TODAY.getFullYear()
  const lo = Math.min(y, props.min ? props.min.getFullYear() : t - (props.max && props.max <= TODAY ? 100 : 5))
  const hi = Math.max(y, props.max ? props.max.getFullYear() : t + 5)
  return Array.from({ length: hi - lo + 1 }, (_, i) => lo + i)
})
const monthOff = (i) => { const a = new Date(month.value.getFullYear(), i, 1); return (props.min && a < first(props.min)) || (props.max && a > props.max) }
const prevOff = computed(() => !!props.min && month.value <= first(props.min))
const nextOff = computed(() => !!props.max && addMonths(month.value, 1) > props.max)

// Range preview: from the start to the hovered day, whichever way round.
const span = computed(() => {
  const a = props.rangeStart, b = props.rangeEnd || props.hover
  return a && b ? (b < a ? [b, a] : [a, b]) : null
})
const picked = computed(() => new Set((props.selectedDates || []).map((s) => (s instanceof Date ? toISO(s) : String(s).slice(0, 10)))))
function off(d) {
  const r = props.disabledDate?.(d)
  if (r) return typeof r === 'string' ? r : 'Not available'
  return (props.min && d < props.min) || (props.max && d > props.max) ? 'Not available' : ''
}
const cells = computed(() => {
  const f = month.value
  const start = addDays(f, -((f.getDay() - props.weekStartsOn + 7) % 7))
  return Array.from({ length: 42 }, (_, i) => {
    const d = addDays(start, i)
    const edge = sameDay(d, props.selected) || sameDay(d, props.rangeStart) || (!!span.value && (sameDay(d, span.value[0]) || sameDay(d, span.value[1]))) || picked.value.has(toISO(d))
    const mid = !edge && !!span.value && d > span.value[0] && d < span.value[1]
    return { d, key: d.getTime(), edge, mid, out: d.getMonth() !== f.getMonth(), why: edge ? '' : off(d), today: sameDay(d, TODAY), focus: sameDay(d, props.focusDate) }
  })
})
defineExpose({ month })
// The month and the year in the header: plain bold text that opens a list.
const HEAD = 'rounded-md px-1.5 py-1 font-semibold text-ink hover:bg-surface-3 focus-visible:focus-ring data-[open]:bg-surface-3'
</script>
<template>
  <div class="w-[272px] select-none p-3 text-ink">
    <div class="mb-2 flex items-center gap-1">
      <button type="button" :class="['grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent [&_svg]:size-4', (nav === 'next' || nav === 'none') && 'invisible']"
        title="Previous month" aria-label="Previous month" :disabled="prevOff" @click="month = addMonths(month, -1)"><Icon name="chevron-left" /></button>
      <div class="flex flex-1 items-center justify-center gap-1 text-sm font-semibold">
        <SelectMenu :model-value="month.getMonth()" :options="MONTHS_LONG.map((m, i) => ({ value: i, label: m, disabled: monthOff(i) }))" aria-label="Month" variant="bare" :caret="false" :class="HEAD"
          @change="(v) => (month = new Date(month.getFullYear(), v, 1))" />
        <SelectMenu :model-value="month.getFullYear()" :options="yearOpts" aria-label="Year" variant="bare" :caret="false" :class="[HEAD, 'num']"
          @change="(v) => (month = new Date(v, month.getMonth(), 1))" />
      </div>
      <button type="button" :class="['grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent [&_svg]:size-4', (nav === 'prev' || nav === 'none') && 'invisible']"
        title="Next month" aria-label="Next month" :disabled="nextOff" @click="month = addMonths(month, 1)"><Icon name="chevron-right" /></button>
    </div>
    <div class="grid grid-cols-7 text-center text-[11.5px] font-semibold text-ink-4">
      <span v-for="d in dow" :key="d" class="py-1">{{ d }}</span>
    </div>
    <div class="grid grid-cols-7 gap-y-0.5" @mouseleave="emit('hover', null)">
      <template v-for="c in cells" :key="c.key">
        <span v-if="c.out && hideOutside" class="h-9" aria-hidden="true" />
        <button v-else type="button" :data-day="toISO(c.d)" :aria-disabled="c.why ? 'true' : undefined" :aria-pressed="c.edge || undefined"
          :aria-label="fmtLong(c.d) + (c.why ? `, ${c.why}` : '')" :title="c.why || undefined"
          @click="!c.why && emit('pick', c.d)" @mouseenter="emit('hover', c.why ? null : c.d)"
          :class="['relative h-9 text-[13px] num transition-colors',
            c.mid ? 'bg-brand-50 text-brand-700' : '',
            c.edge ? 'z-[1] rounded-lg bg-brand-500 font-semibold text-on-brand shadow-sm' : c.mid ? '' : c.why ? 'rounded-lg' : 'rounded-lg hover:bg-surface-3',
            c.out && !c.edge ? 'text-ink-4' : !c.edge && !c.mid ? 'text-ink' : '',
            c.why && 'cursor-not-allowed opacity-30',
            c.focus && (c.edge ? 'ring-2 ring-inset ring-on-brand/70' : 'rounded-lg ring-2 ring-inset ring-brand-500')]">
          {{ c.d.getDate() }}
          <span v-if="c.today && !c.edge" class="absolute bottom-1 left-1/2 size-1 -translate-x-1/2 rounded-full bg-brand-500" />
        </button>
      </template>
    </div>
  </div>
</template>
