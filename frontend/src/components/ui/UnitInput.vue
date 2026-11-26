<script setup>
/**
 * A quantity and its unit in one joined field: 12 m², 3 days, 40 sheets.
 * Two v-models: value (a Number, or null when empty) and unit.
 * <UnitInput v-model:value="line.qty" v-model:unit="line.unit" :units="['each', 'hour', 'day', 'm', 'm²']" />
 * units: strings or [{ value, label, plural, precision }].
 *   plural is used when the quantity is not 1 ("1 sheet", "12 sheets").
 * precision: the most decimals kept (a unit's own precision wins; default 6).
 * The number is rounded and clamped to min / max on blur or Enter.
 * convert: what one of each unit is worth in a shared base, { m: 1, cm: 0.01, mm: 0.001 },
 *   or a list of such maps (lengths, weights).
 * convert-on-change: picking another unit from the same map rescales the number (2.4 m becomes 2400 mm)
 *   and emits `convert` with { from, to, value }. Without it, or between units that do not share a map,
 *   the number stays as typed.
 * readonly prints plain text, "12 m²", with thousands separators.
 * With a single unit the picker is a fixed label.
 * unit-label names the unit picker for screen readers (default "Unit").
 * aria-label, id and aria-describedby go to the number input; class and style to the field.
 */
import { computed, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  units: { type: Array, default: () => [] }, precision: Number, min: Number, max: Number,
  convert: [Object, Array], convertOnChange: Boolean, unitLabel: { type: String, default: 'Unit' },
  placeholder: { type: String, default: '0' }, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const value = defineModel('value', { type: Number, default: null })
const unit = defineModel('unit', { type: String, default: '' })
const emit = defineEmits(['convert'])
const uid = useId()

const list = computed(() => {
  const out = props.units.map((u) => (u && typeof u === 'object' ? { ...u, value: String(u.value ?? u.label), label: String(u.label ?? u.value) } : { value: String(u), label: String(u) }))
  if (unit.value && !out.some((u) => u.value === unit.value)) out.unshift({ value: unit.value, label: unit.value })
  return out
})
const find = (v) => list.value.find((u) => u.value === v)
const cur = computed(() => find(unit.value))
const dpOf = (u) => u?.precision ?? props.precision ?? 6
const round = (v, dp) => { const f = 10 ** dp; return Math.round(v * f) / f }
const clamp = (v) => Math.min(props.max ?? Infinity, Math.max(props.min ?? -Infinity, v))
const fmt = (v, u = cur.value) => (v == null || !Number.isFinite(v) ? '' : String(round(v, dpOf(u))))
/** null for an empty field, undefined for text that is not a number. */
function parse(s) {
  const t = String(s ?? '').replace(/[\s,]/g, '')
  if (!t) return null
  const n = Number(t)
  return Number.isFinite(n) ? n : undefined
}
/** "sheet" for exactly 1, otherwise the plural when the unit has one. */
const word = (u, n) => (u ? (n === 1 || u.plural == null ? u.label : u.plural) : '')

const text = ref(fmt(value.value))
watch(value, (v) => { if (parse(text.value) !== v) text.value = fmt(v) })
const allowNeg = computed(() => !(props.min >= 0))

function set(v, u = cur.value) {
  const next = v == null ? null : clamp(round(v, dpOf(u)))
  if (next !== value.value) value.value = next
  text.value = fmt(next, u)
}
function onInput(e) {
  text.value = e.target.value
  const n = parse(text.value)
  if (n === null) value.value = null
  else if (n !== undefined) value.value = n // rounded and clamped on blur
}
function onBeforeInput(e) {
  const bad = allowNeg.value ? /[^\d.,\s-]/ : /[^\d.,\s]/
  if (e.data && bad.test(e.data)) e.preventDefault()
}
function commit() { const n = parse(text.value); set(n === undefined ? value.value : n) }

const maps = computed(() => (Array.isArray(props.convert) ? props.convert : props.convert ? [props.convert] : []))
/** How many `to` make one `from`, or null when the two do not share a map. */
function factor(from, to) {
  const m = maps.value.find((g) => g && g[from] > 0 && g[to] > 0)
  return m ? m[from] / m[to] : null
}
function pickUnit(next) {
  const from = unit.value
  if (next === from) return
  unit.value = next
  // The parent owns both models, so work from what was typed and the unit just picked, not from the models.
  const typed = parse(text.value)
  const n = typed === undefined ? value.value : typed
  const u = find(next)
  const f = props.convertOnChange && n != null ? factor(from, next) : null
  if (f == null || f === 1) { if (n != null) set(n, u); return }
  const scaled = round(round(n * f, 9), dpOf(u)) // the first rounding takes out floating point noise (2.4 x 1000 = 2400.0000000000005)
  if (scaled !== value.value) value.value = scaled
  text.value = fmt(scaled, u)
  emit('convert', { from, to: next, value: scaled })
}

const readText = computed(() => {
  if (value.value == null) return ''
  const n = round(value.value, dpOf(cur.value))
  return [n.toLocaleString('en-AU', { maximumFractionDigits: 6 }), word(cur.value, n)].filter(Boolean).join(' ')
})
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <span v-if="readonly" :id="$attrs.id" :class="['num text-sm', readText ? 'text-ink' : 'text-ink-4', $attrs.class]" :style="$attrs.style">{{ readText || '-' }}</span>
  <div v-else :class="[INPUT_SHELL, shellSize(size), '!gap-0', error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', disabled && '!bg-surface-2 text-ink-3 !shadow-none', $attrs.class]"
    :style="[width && { width }, $attrs.style]">
    <input v-bind="rest($attrs)" :id="$attrs.id || uid" :value="text" type="text" inputmode="decimal" autocomplete="off"
      :placeholder="placeholder" :disabled="disabled" :aria-invalid="error || undefined"
      :class="['num min-w-0 flex-1 self-stretch bg-transparent text-right outline-none placeholder:text-ink-4', size === 'sm' ? 'pr-2' : 'pr-2.5']"
      @beforeinput="onBeforeInput" @input="onInput" @blur="commit" @keydown.enter="commit" />
    <span v-if="list.length < 2" data-unit :class="['flex shrink-0 items-center self-stretch rounded-r-[7px] border-l border-line bg-surface-2 text-[13.5px] text-ink-3 dark:bg-surface-3', size === 'sm' ? '-mr-2.5 px-2.5' : '-mr-3 px-3']">{{ word(cur || list[0], value) || unitLabel }}</span>
    <SelectMenu v-else :model-value="cur ? unit : undefined" :options="list.map((u) => ({ value: u.value, label: word(u, value) }))" :placeholder="unitLabel" :aria-label="unitLabel" :disabled="disabled" data-unit
      variant="bare" align="right"
      :class="['max-w-[9.5rem] shrink-0 self-stretch rounded-r-[7px] border-l border-line bg-surface-2 pr-2 text-[13.5px] text-ink-2 transition-colors hover:bg-surface-3 focus-visible:shadow-[inset_0_0_0_1.5px_var(--color-brand-500)] data-[open]:shadow-[inset_0_0_0_1.5px_var(--color-brand-500)] disabled:text-ink-3 disabled:hover:bg-surface-2 dark:bg-surface-3 dark:hover:bg-line motion-reduce:transition-none',
        size === 'sm' ? '-mr-2.5 pl-2.5' : '-mr-3 pl-3']"
      @change="pickUnit" />
  </div>
</template>
