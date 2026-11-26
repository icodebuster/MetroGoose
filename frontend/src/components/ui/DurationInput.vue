<script setup>
/**
 * Duration field. People type it the way they say it and the field tidies it when they leave.
 * v-model is minutes (a Number), or null when the field is empty.
 * <DurationInput v-model="task.estimate" :step="30" :max="2400" aria-label="Estimate" />
 * Reads 2h 30m, 2.5h, 150m, 1d 4h, 2:30, :45 and a bare 90. A bare whole number is minutes
 *   (default-unit="h" makes it hours); a bare decimal (1.5) is always hours.
 * hours-per-day (default 8) is the length of a day.
 * display: short ("2h 30m") | long ("2 hours 30 minutes") | decimal ("2.5 h").
 * days: the tidy form counts days ("1d 4h" instead of "12h").
 * Arrow up / down step by `step` minutes (default 15) and land on the step grid.
 *   Shift, Page up and Page down step x4.
 * Clamped to min (default 0) and max on blur or Enter.
 * While you type, the reading shows at the end of the field ("90" reads "1h 30m").
 * Text it cannot read: the field turns red, invalid-text shows under it (set it to '' for the border alone),
 *   `invalid` is emitted with the text, and the value goes back to what it was before the edit.
 *   Esc puts the last good value back in the field.
 * icon: a leading icon. aria-label, id and aria-describedby go to the input; class and style to the field.
 * To print a duration elsewhere: import { formatDuration, parseDuration } from '@/components/ui/durationText'.
 */
import { computed, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { formatDuration, parseDuration } from './durationText'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  min: { type: Number, default: 0 }, max: Number, step: { type: Number, default: 15 }, hoursPerDay: { type: Number, default: 8 },
  display: { type: String, default: 'short' }, days: Boolean, defaultUnit: { type: String, default: 'm' },
  invalidText: { type: String, default: 'Not a duration. Try 2h 30m, 1.5h or 90.' },
  placeholder: { type: String, default: 'e.g. 2h 30m' }, icon: String, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: Number, default: null })
const emit = defineEmits(['invalid'])
const uid = useId()

const fmt = (v) => formatDuration(v, { display: props.display, hoursPerDay: props.hoursPerDay, days: props.days })
/** Minutes, null for an empty field, undefined for text that is not a duration. */
const parse = (s) => parseDuration(s, { hoursPerDay: props.hoursPerDay, unit: props.defaultUnit })
const clamp = (v) => Math.min(props.max ?? Infinity, Math.max(props.min ?? -Infinity, v))

const text = ref(fmt(model.value))
const bad = ref(false)
const focused = ref(false)
let before = model.value // the value when the edit began: what a bad entry falls back to
// An outside change rewrites the field. Our own writes come back too: text that already reads as the value is left alone,
// and so is text that could not be read while the value sits at its fallback.
watch(model, (v) => { if (bad.value ? v === before : parse(text.value) === v) return; text.value = fmt(v); bad.value = false })
watch(() => [props.display, props.days, props.hoursPerDay], () => { if (!bad.value) text.value = fmt(model.value) })
const locked = computed(() => props.disabled || props.readonly)
/** What the typed text will become, shown while it still reads differently ("90" -> "1h 30m"). */
const reading = computed(() => {
  if (!focused.value || locked.value) return ''
  const n = parse(text.value)
  if (n == null) return ''
  const tidy = fmt(clamp(n))
  return tidy === text.value.trim() ? '' : tidy
})

function set(v) {
  const next = v == null ? null : clamp(v)
  bad.value = false
  if (next !== model.value) model.value = next
  text.value = fmt(next)
  before = next
}
function onFocus() { focused.value = true; before = model.value }
function onInput(e) {
  text.value = e.target.value
  bad.value = false
  const n = parse(text.value)
  if (n === null) model.value = null
  else if (n !== undefined) model.value = n // clamped on blur, so typing 1 on the way to 1h is never forced up to the minimum
}
/** Tidy the text and clamp. Text that cannot be read stays in the field, marked, and the value from before the edit is kept. */
function commit() {
  const n = parse(text.value)
  if (n === undefined) {
    bad.value = true
    if (model.value !== before) model.value = before
    emit('invalid', text.value)
    return
  }
  set(n)
}
function onBlur() { focused.value = false; if (!locked.value) commit() }
function stepBy(n) {
  if (locked.value) return
  const typed = parse(text.value)
  const base = typed == null ? model.value ?? 0 : typed
  const s = props.step > 0 ? props.step : 1
  // Land on the step grid: 50 goes up to 60, not 65.
  set((n > 0 ? Math.floor(base / s) : Math.ceil(base / s)) * s + n * s)
}
function onKey(e) {
  const big = e.shiftKey ? 4 : 1
  const n = { ArrowUp: big, ArrowDown: -big, PageUp: 4, PageDown: -4 }[e.key]
  if (n) { e.preventDefault(); stepBy(n) }
  else if (e.key === 'Enter') { if (!locked.value) commit() }
  else if (e.key === 'Escape' && !locked.value && (bad.value || text.value !== fmt(before))) {
    e.stopPropagation() // a changed field uses Esc to put itself back; an unchanged one lets it through (to close a modal)
    set(before)
  }
}
const describedBy = computed(() => [bad.value && props.invalidText ? `${uid}-err` : null].filter(Boolean))
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <div :class="['min-w-0', $attrs.class]" :style="[width && { width }, $attrs.style]">
    <div :class="[INPUT_SHELL, shellSize(size), error || bad ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none']">
      <Icon v-if="icon" :name="icon" />
      <input v-bind="rest($attrs)" :id="$attrs.id || uid" :value="text" type="text" role="spinbutton" autocomplete="off" autocapitalize="off" spellcheck="false"
        :placeholder="placeholder" :disabled="disabled" :readonly="readonly"
        :aria-valuenow="model ?? undefined" :aria-valuemin="min" :aria-valuemax="max"
        :aria-valuetext="model == null ? undefined : formatDuration(model, { display: 'long', hoursPerDay, days })" :aria-invalid="error || bad || undefined"
        :aria-describedby="[$attrs['aria-describedby'], ...describedBy].filter(Boolean).join(' ') || undefined"
        class="num min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4"
        @focus="onFocus" @input="onInput" @blur="onBlur" @keydown="onKey" />
      <span v-if="reading" aria-hidden="true" data-reading class="num shrink-0 text-[12.5px] text-ink-4">{{ reading }}</span>
    </div>
    <p v-if="bad && invalidText" :id="`${uid}-err`" role="alert" class="mt-1.5 text-[12.5px] leading-[17px] text-red-700 dark:text-red-300">{{ invalidText }}</p>
  </div>
</template>
