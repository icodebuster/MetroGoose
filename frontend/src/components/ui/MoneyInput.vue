<script setup>
/**
 * Currency field. Shows $12,500.50 when idle and the raw number (12500.5) while editing. v-model is a Number, or null when empty.
 * <MoneyInput v-model="quote" :precision="0" :min="0" gst="ex" aria-label="Quote value" />
 * currency / locale: AUD and en-AU by default. precision: decimals (2 = cents, 0 = whole dollars).
 * Negative amounts (credits) are allowed unless min >= 0. Shorthand: 12.5k = 12,500, 1.2m = 1,200,000.
 * gst: 'ex' or 'inc' says which figure is typed; the other one shows under the field (gst-placement="below") or inside it ("suffix").
 * GST is 10% (gst-rate). Rounded to precision and clamped to min / max on blur or Enter. aria-label and id go to the input.
 */
import { computed, ref, useId, watch } from 'vue'
import { INPUT_SHELL, shellSize } from './inputBase'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  currency: { type: String, default: 'AUD' }, locale: { type: String, default: 'en-AU' }, precision: { type: Number, default: 2 },
  min: Number, max: Number, gst: String, gstPlacement: { type: String, default: 'below' }, gstRate: { type: Number, default: 0.1 },
  placeholder: String, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: Number, default: null })
const uid = useId()

const opts = (dp) => ({ minimumFractionDigits: dp, maximumFractionDigits: dp })
const numFmt = computed(() => new Intl.NumberFormat(props.locale, opts(props.precision)))
const parts = computed(() => new Intl.NumberFormat(props.locale, { style: 'currency', currency: props.currency, ...opts(props.precision) }).formatToParts(1234.5))
const symbol = computed(() => parts.value.find((p) => p.type === 'currency')?.value || '$')
// Some locales write the symbol after the number (12.500,50 €).
const symbolAfter = computed(() => parts.value.findIndex((p) => p.type === 'currency') > parts.value.findIndex((p) => p.type === 'integer'))
const sep = computed(() => {
  const p = new Intl.NumberFormat(props.locale, { useGrouping: true }).formatToParts(12345.6)
  return { group: p.find((x) => x.type === 'group')?.value || ',', decimal: p.find((x) => x.type === 'decimal')?.value || '.' }
})
const round = (v, dp = props.precision) => { const f = 10 ** dp; return Math.round(v * f) / f }
const clamp = (v) => Math.min(props.max ?? Infinity, Math.max(props.min ?? -Infinity, v))
const allowNeg = computed(() => !(props.min >= 0))
const raw = (v) => (v == null ? '' : String(v).replace('.', sep.value.decimal))
const pretty = (v) => (v == null ? '' : numFmt.value.format(Math.abs(v)))
/** Full money string for helper text: cents only when there are any. */
function money(v) {
  const dp = Number.isInteger(round(v, 2)) ? props.precision : 2
  return new Intl.NumberFormat(props.locale, { style: 'currency', currency: props.currency, ...opts(dp) }).format(round(v, 2))
}
/** null for an empty field, undefined for text that is not an amount. Accepts $, separators, (1,250) for a credit, and k / m. */
function parse(s) {
  let t = String(s ?? '').trim().toLowerCase()
  if (!t) return null
  const mult = /k$/.test(t) ? 1e3 : /m$/.test(t) ? 1e6 : 1
  const neg = t.includes('-') || /^\(.*\)$/.test(t)
  t = t.replace(/[^\d.,]/g, '').split(sep.value.group).join('').replace(sep.value.decimal, '.')
  if (!t) return undefined
  const n = Number(t) * mult
  return Number.isFinite(n) ? (neg ? -n : n) : undefined
}

const focused = ref(false)
const text = ref(pretty(model.value))
watch(model, (v) => {
  if (!focused.value) text.value = pretty(v)
  else if (parse(text.value) !== v) text.value = raw(v)
})
const negative = computed(() => !focused.value && model.value < 0)
const shownPrefix = computed(() => (negative.value ? '-' : '') + symbol.value)

// Swap to the raw number in the DOM straight away (not on the next render) and select it, so typing replaces it.
function onFocus(e) { focused.value = true; text.value = raw(model.value); e.target.value = text.value; e.target.select() }
function onInput(e) {
  text.value = e.target.value
  const n = parse(text.value)
  if (n === null) model.value = null
  else if (n !== undefined) model.value = round(n)
}
function onBeforeInput(e) {
  const bad = allowNeg.value ? /[^\d.,\s$()kKmM-]/ : /[^\d.,\s$kKmM]/
  if (e.data && bad.test(e.data)) e.preventDefault()
}
function commit() {
  const n = parse(text.value)
  const v = n === undefined ? model.value : n
  const next = v == null ? null : clamp(round(v))
  if (next !== model.value) model.value = next
  text.value = focused.value ? raw(next) : pretty(next)
}
function onBlur() { focused.value = false; commit() }

const gstInfo = computed(() => {
  const v = model.value
  if (!props.gst || v == null) return null
  const r = props.gstRate
  return props.gst === 'inc'
    ? { typed: 'inc GST', other: money(v / (1 + r)), otherLabel: 'ex GST', tax: money(v - v / (1 + r)) }
    : { typed: 'ex GST', other: money(v * (1 + r)), otherLabel: 'inc GST', tax: money(v * r) }
})
const typedLabel = computed(() => (props.gst === 'inc' ? 'inc GST' : props.gst ? 'ex GST' : ''))
const locked = computed(() => props.disabled || props.readonly)
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <div :class="['min-w-0', $attrs.class]" :style="[width && { width }, $attrs.style]">
    <div :class="[INPUT_SHELL, shellSize(size), error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none']">
      <span v-if="!symbolAfter" class="-mr-1 shrink-0 text-[13.5px] text-ink-3">{{ shownPrefix }}</span>
      <span v-else-if="negative" class="-mr-1 shrink-0 text-[13.5px] text-ink-3">-</span>
      <input v-bind="rest($attrs)" :id="$attrs.id || uid" :value="text" type="text" inputmode="decimal" autocomplete="off"
        :placeholder="placeholder ?? pretty(0)" :disabled="disabled" :readonly="readonly" :aria-invalid="error || undefined"
        :aria-describedby="[$attrs['aria-describedby'], gstInfo && gstPlacement === 'below' ? `${uid}-gst` : null].filter(Boolean).join(' ') || undefined"
        class="num min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4"
        @focus="onFocus" @beforeinput="onBeforeInput" @input="onInput" @blur="onBlur" @keydown.enter="commit" />
      <span v-if="symbolAfter" class="shrink-0 text-[13.5px] text-ink-3">{{ symbol }}</span>
      <span v-if="typedLabel && !(gstPlacement === 'suffix' && gstInfo)" class="shrink-0 text-[12.5px] text-ink-4">{{ typedLabel }}</span>
      <span v-if="gstInfo && gstPlacement === 'suffix'" :class="['flex shrink-0 items-center self-stretch rounded-r-lg border-l border-line bg-surface-2 text-[12.5px] text-ink-3 dark:bg-surface-3', size === 'sm' ? '-mr-2.5 px-2.5' : '-mr-3 px-3']">
        <span class="num font-semibold text-ink-2">{{ gstInfo.other }}</span>&nbsp;{{ gstInfo.otherLabel }}
      </span>
    </div>
    <p v-if="gstInfo && gstPlacement === 'below'" :id="`${uid}-gst`" class="mt-1.5 text-[12.5px] leading-[17px] text-ink-3">
      <span class="num font-semibold text-ink-2">{{ gstInfo.other }}</span> {{ gstInfo.otherLabel }}<span class="text-ink-4"> · </span>GST <span class="num">{{ gstInfo.tax }}</span>
    </p>
  </div>
</template>
