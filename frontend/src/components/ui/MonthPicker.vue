<script setup>
/**
 * Month and year picker, for billing periods, report months and timesheet runs.
 * v-model is 'YYYY-MM' ('2026-10') or ''. Displays 'October 2026'.
 * <MonthPicker v-model="billing" max="today" placeholder="Select month..." />
 * min / max: 'YYYY-MM', an ISO date or 'today' (max="today" = no future months). The year stepper stops at the limits.
 * Keyboard: arrows move, Enter picks, Page up / Page down change the year, Esc closes, Backspace clears.
 */
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { MONTHS, TODAY, addMonths, fmtMonth, parseMonthKey, toMonthKey } from '@/lib/dates'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  placeholder: { type: String, default: 'Select month...' }, icon: { type: String, default: 'calendar' },
  min: String, max: String, error: Boolean, disabled: Boolean, clearable: { type: Boolean, default: true }, size: String, width: String,
})
const model = defineModel({ type: String })

const sel = computed(() => parseMonthKey(model.value))
const lo = computed(() => parseMonthKey(props.min)), hi = computed(() => parseMonthKey(props.max))
const thisMonth = new Date(TODAY.getFullYear(), TODAY.getMonth(), 1)
const off = (d) => !!((lo.value && d < lo.value) || (hi.value && d > hi.value))
const year = ref(TODAY.getFullYear())
const cursor = ref(0) // month index in the shown year
const kb = ref(false) // the cursor ring shows only while the keyboard is in use
const cells = computed(() => MONTHS.map((m, i) => {
  const d = new Date(year.value, i, 1)
  return { i, m, d, key: toMonthKey(d), on: model.value === toMonthKey(d), now: +d === +thisMonth, off: off(d) }
}))
const yearOff = (y) => !!((lo.value && y < lo.value.getFullYear()) || (hi.value && y > hi.value.getFullYear()))
const shortcuts = computed(() => [['This month', thisMonth], ['Last month', addMonths(thisMonth, -1)], ['Next month', addMonths(thisMonth, 1)]].filter(([, d]) => !off(d)).slice(0, 2))

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 272, maxHeight: 340 })
function openPanel() {
  if (props.disabled || open.value) return
  const d = sel.value || (hi.value && hi.value < thisMonth ? hi.value : lo.value && lo.value > thisMonth ? lo.value : thisMonth)
  year.value = d.getFullYear(); cursor.value = d.getMonth(); kb.value = false
  show()
}
function choose(d) { if (off(d)) return; model.value = toMonthKey(d); hide() }
function clear() { model.value = ''; hide() }
function stepYear(k) { if (!yearOff(year.value + k)) year.value += k }
function onKey(e) {
  if (props.disabled) return
  if (!open.value) {
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); openPanel(); kb.value = true }
    else if ((e.key === 'Backspace' || e.key === 'Delete') && model.value && props.clearable) { e.preventDefault(); clear() }
    return
  }
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -3, ArrowDown: 3 }[e.key]
  if (step) {
    e.preventDefault(); kb.value = true
    const n = year.value * 12 + cursor.value + step, y = Math.floor(n / 12)
    if (!yearOff(y)) { year.value = y; cursor.value = n - y * 12 }
  } else if (e.key === 'PageUp' || e.key === 'PageDown') { e.preventDefault(); stepYear(e.key === 'PageUp' ? -1 : 1) }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(new Date(year.value, cursor.value, 1)) }
  else if (e.key === 'Tab') hide()
}
</script>
<template>
  <div ref="trigger" v-bind="$attrs" role="combobox" :tabindex="disabled ? -1 : 0" aria-haspopup="dialog" :aria-expanded="open" :aria-disabled="disabled || undefined" :aria-invalid="error || undefined"
    :style="width && { width }" @click="open ? hide() : openPanel()" @keydown="onKey"
    :class="[INPUT_SHELL, shellSize(size), 'select-none outline-none', disabled ? 'cursor-not-allowed !bg-surface-2 !shadow-none' : 'cursor-pointer', open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong']">
    <Icon :name="icon" :class="open && '!text-brand-600'" />
    <span :class="['min-w-0 flex-1 truncate', !sel && 'text-ink-4', sel && disabled && 'text-ink-3']">{{ sel ? fmtMonth(sel) : placeholder }}</span>
    <button v-if="sel && clearable && !disabled" type="button" tabindex="-1" title="Clear" aria-label="Clear month" class="grid size-5 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5"
      @click.stop="clear"><Icon name="x" /></button>
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="{ ...style, width: 'auto' }" role="dialog" aria-label="Choose a month" class="z-[80] w-[272px] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" @mousedown.prevent @mousemove="kb = false">
        <div class="select-none p-3">
          <div class="mb-2 flex items-center gap-1">
            <button type="button" title="Previous year" aria-label="Previous year" :disabled="yearOff(year - 1)" class="grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent [&_svg]:size-4" @click="stepYear(-1)"><Icon name="chevron-left" /></button>
            <div class="num flex-1 text-center text-sm font-semibold">{{ year }}</div>
            <button type="button" title="Next year" aria-label="Next year" :disabled="yearOff(year + 1)" class="grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent [&_svg]:size-4" @click="stepYear(1)"><Icon name="chevron-right" /></button>
          </div>
          <div class="grid grid-cols-3 gap-1.5" role="listbox" :aria-label="`Months of ${year}`">
            <button v-for="c in cells" :key="c.key" type="button" role="option" :aria-selected="c.on" :aria-label="fmtMonth(c.d)" :disabled="c.off" :data-month="c.key"
              :title="c.off ? (hi && c.d > hi ? 'After the latest month' : 'Before the earliest month') : undefined" @click="choose(c.d)" @mouseenter="cursor = c.i"
              :class="['relative h-10 rounded-lg text-[13px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-30',
                c.on ? 'bg-brand-500 font-semibold text-on-brand shadow-sm' : 'text-ink hover:bg-surface-3 disabled:hover:bg-transparent',
                kb && c.i === cursor && (c.on ? 'ring-2 ring-inset ring-on-brand/70' : 'ring-2 ring-inset ring-brand-500')]">
              {{ c.m }}
              <span v-if="c.now && !c.on" class="absolute bottom-1.5 left-1/2 size-1 -translate-x-1/2 rounded-full bg-brand-500" />
            </button>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-1 border-t border-line bg-surface-2 px-3 py-2.5 text-[12px]">
          <button v-for="[label, d] in shortcuts" :key="label" type="button" class="rounded-md px-2 py-1 font-medium text-ink-2 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="choose(d)">{{ label }}</button>
          <span class="flex-1" />
          <button v-if="sel && clearable" type="button" class="rounded-md px-2 py-1 font-medium text-ink-3 hover:bg-surface hover:text-ink dark:hover:bg-surface-3" @click="clear">Clear</button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
