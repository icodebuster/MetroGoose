<script setup>
/**
 * Percentage field: a number with a % sign.
 * v-model is a Number (12.5 means 12.5%), or null when the field is empty.
 * <PercentInput v-model="line.markup" :min="0" :max="200" :step="0.5" :of="line.cost" aria-label="Markup" />
 * step (default 1): arrow up / down step, Shift or Page up / down step x10.
 *   Home / End jump to min / max when they are set.
 * precision: decimals kept (default: the decimals in step).
 * Typing is free; the value is rounded and clamped to min / max on blur or Enter.
 * of: the amount the percentage is taken of. The field then shows what it comes to, "= $5,580.00",
 *   under it (of-placement="below") or inside it ("suffix").
 * of-label: words after the figure ("= $5,580.00 markup").
 * format: (amount, percent) => string for that figure (default: dollars and cents).
 * align: left (default, like the money field) or right, for a column of figures in a table.
 * The field fills its container; set width, or size it from the grid it sits in.
 * aria-label, id and aria-describedby go to the input; class and style to the field.
 */
import { computed, ref, useId, watch } from 'vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { money } from '@/lib/format'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  min: Number, max: Number, step: { type: Number, default: 1 }, precision: Number,
  of: Number, ofPlacement: { type: String, default: 'below' }, ofLabel: String, format: Function, align: { type: String, default: 'left' },
  placeholder: { type: String, default: '0' }, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: Number, default: null })
const uid = useId()

const dp = computed(() => props.precision ?? (String(props.step).split('.')[1] || '').length)
const round = (v) => { const f = 10 ** dp.value; return Math.round(v * f) / f }
const clamp = (v) => Math.min(props.max ?? Infinity, Math.max(props.min ?? -Infinity, v))
const fmt = (v) => (v == null || !Number.isFinite(v) ? '' : String(round(v)))
/** null for an empty field, undefined for text that is not a number. A typed % sign is ignored. */
function parse(s) {
  const t = String(s ?? '').replace(/[\s,%]/g, '')
  if (!t) return null
  const n = Number(t)
  return Number.isFinite(n) ? n : undefined
}

const text = ref(fmt(model.value))
watch(model, (v) => { if (parse(text.value) !== v) text.value = fmt(v) })
const locked = computed(() => props.disabled || props.readonly)
const allowNeg = computed(() => !(props.min >= 0))

function set(v) {
  const next = v == null ? null : clamp(round(v))
  if (next !== model.value) model.value = next
  text.value = fmt(next)
}
function onInput(e) {
  text.value = e.target.value
  const n = parse(text.value)
  if (n === null) model.value = null
  else if (n !== undefined) model.value = round(n) // clamped on blur, so typing 1 on the way to 12 is never forced up to the minimum
}
function onBeforeInput(e) {
  const bad = allowNeg.value ? /[^\d.,%\s-]/ : /[^\d.,%\s]/
  if (e.data && bad.test(e.data)) e.preventDefault()
}
function commit() { const n = parse(text.value); set(n === undefined ? model.value : n) }
function stepBy(n) {
  if (locked.value) return
  const typed = parse(text.value)
  set((typed == null ? model.value ?? 0 : typed) + n * props.step)
}
function onKey(e) {
  const big = e.shiftKey ? 10 : 1
  const n = { ArrowUp: big, ArrowDown: -big, PageUp: 10, PageDown: -10 }[e.key]
  if (n) { e.preventDefault(); stepBy(n) }
  else if (e.key === 'Home' && props.min != null && !locked.value) { e.preventDefault(); set(props.min) }
  else if (e.key === 'End' && props.max != null && !locked.value) { e.preventDefault(); set(props.max) }
  else if (e.key === 'Enter') commit()
}

/** What the percentage comes to, as text: "$5,580.00". Empty until there is both a base and a value. */
const amount = computed(() => {
  if (props.of == null || model.value == null) return ''
  const v = (props.of * model.value) / 100
  return props.format ? String(props.format(v, model.value)) : money(Math.round(v * 100) / 100, 2)
})
const below = computed(() => amount.value && props.ofPlacement !== 'suffix')
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <div :class="['w-full min-w-0', $attrs.class]" :style="[width && { width }, $attrs.style]">
    <div :class="[INPUT_SHELL, shellSize(size), error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none']">
      <label :class="['flex min-w-0 flex-1 cursor-text items-center self-stretch', align === 'right' && 'justify-end']">
        <!-- The input takes the width of a hidden copy of its text, so the % sign sits against the number. -->
        <span class="inline-grid min-w-[1ch] max-w-full overflow-hidden">
          <span aria-hidden="true" class="num invisible col-start-1 row-start-1 whitespace-pre pr-px">{{ text || placeholder }}</span>
          <input v-bind="rest($attrs)" :id="$attrs.id || uid" :value="text" type="text" inputmode="decimal" role="spinbutton" autocomplete="off"
            :placeholder="placeholder" :disabled="disabled" :readonly="readonly"
            :aria-valuenow="model ?? undefined" :aria-valuemin="min" :aria-valuemax="max" :aria-valuetext="model == null ? undefined : `${fmt(model)}%`" :aria-invalid="error || undefined"
            :aria-describedby="[$attrs['aria-describedby'], below ? `${uid}-of` : null].filter(Boolean).join(' ') || undefined"
            class="num col-start-1 row-start-1 w-0 min-w-full bg-transparent outline-none placeholder:text-ink-4"
            @beforeinput="onBeforeInput" @input="onInput" @keydown="onKey" @blur="commit" />
        </span>
        <span class="ml-0.5 shrink-0 text-[13.5px] text-ink-3" aria-hidden="true">%</span>
      </label>
      <span v-if="amount && ofPlacement === 'suffix'" data-of :class="['flex shrink-0 items-center self-stretch rounded-r-[7px] border-l border-line bg-surface-2 text-[12.5px] text-ink-3 dark:bg-surface-3', size === 'sm' ? '-mr-2.5 px-2.5' : '-mr-3 px-3']">
        <span class="whitespace-nowrap">= <span class="num font-semibold text-ink-2">{{ amount }}</span>{{ ofLabel ? ` ${ofLabel}` : '' }}</span>
      </span>
    </div>
    <p v-if="below" :id="`${uid}-of`" data-of class="mt-1.5 text-[12.5px] leading-[17px] text-ink-3">
      = <span class="num font-semibold text-ink-2">{{ amount }}</span>{{ ofLabel ? ` ${ofLabel}` : '' }}
    </p>
  </div>
</template>
