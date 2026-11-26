<script setup>
/**
 * Number field with - / + steppers. v-model is a Number, or null when the field is empty.
 * <NumberInput v-model="area" :min="9" :max="400" :step="3" suffix="m²" aria-label="Stand area" />
 * <NumberInput v-model="margin" :step="0.5" suffix="%" size="sm" error />
 * Arrow up / down step (Shift x10), Page up / down step x10, Home / End jump to min / max. Holding a stepper repeats.
 * Typing is free: the value is rounded to `precision` (default: the decimals in `step`) and clamped to min / max on blur or Enter.
 * aria-label, id and aria-describedby go to the input; class and style to the field.
 */
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  min: Number, max: Number, step: { type: Number, default: 1 }, precision: Number, prefix: String, suffix: String,
  placeholder: String, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: Number, default: null })
const uid = useId()

const dp = computed(() => props.precision ?? (String(props.step).split('.')[1] || '').length)
const round = (v) => { const f = 10 ** dp.value; return Math.round(v * f) / f }
const clamp = (v) => Math.min(props.max ?? Infinity, Math.max(props.min ?? -Infinity, v))
const fmt = (v) => (v == null || !Number.isFinite(v) ? '' : round(v).toFixed(dp.value))
/** null for an empty field, undefined for text that is not a number. */
function parse(s) {
  const t = String(s ?? '').replace(/[\s,]/g, '')
  if (!t) return null
  const n = Number(t)
  return Number.isFinite(n) ? n : undefined
}

const text = ref(fmt(model.value))
watch(model, (v) => { if (parse(text.value) !== v) text.value = fmt(v) })
const locked = computed(() => props.disabled || props.readonly)
const atMin = computed(() => props.min != null && model.value != null && model.value <= props.min)
const atMax = computed(() => props.max != null && model.value != null && model.value >= props.max)
const valueText = computed(() => (text.value ? [props.prefix, text.value, props.suffix].filter(Boolean).join(' ') : undefined))
// The input grows with its text so the number, prefix and suffix sit together in the middle of the field.
const inputWidth = computed(() => `${Math.max(2, (text.value || props.placeholder || '').length) + 1}ch`)

function set(v) {
  const next = v == null ? null : clamp(round(v))
  const changed = next !== model.value
  model.value = next
  text.value = fmt(next)
  return changed
}
function onInput(e) {
  text.value = e.target.value
  const n = parse(text.value)
  if (n === null) model.value = null
  else if (n !== undefined) model.value = round(n) // clamped on blur, so typing 1 on the way to 12 is never forced up to the minimum
}
function onBeforeInput(e) { if (e.data && /[^\d.,\-\s]/.test(e.data)) e.preventDefault() }
function commit() { const n = parse(text.value); set(n === undefined ? model.value : n) }
/** Step by n steps. Returns false when nothing changed (at a limit), which stops a held stepper. */
function stepBy(n) {
  if (locked.value) return false
  const typed = parse(text.value)
  const base = typed == null ? model.value ?? 0 : typed
  return set(base + n * props.step)
}
function onKey(e) {
  const big = e.shiftKey ? 10 : 1
  const n = { ArrowUp: big, ArrowDown: -big, PageUp: 10, PageDown: -10 }[e.key]
  if (n) { e.preventDefault(); stepBy(n) }
  else if (e.key === 'Home' && props.min != null && !locked.value) { e.preventDefault(); set(props.min) }
  else if (e.key === 'End' && props.max != null && !locked.value) { e.preventDefault(); set(props.max) }
  else if (e.key === 'Enter') commit()
}

// Holding a stepper: one step now, a pause, then repeats that speed up. Shift steps x10.
let timer = 0
function hold(dir, e) {
  if (e.button !== 0) return
  e.preventDefault() // keep focus and the text selection where they are
  release()
  const n = dir * (e.shiftKey ? 10 : 1)
  if (!stepBy(n)) return
  const rep = (ms) => (timer = setTimeout(() => { if (stepBy(n)) rep(ms > 100 ? 90 : Math.max(35, ms * 0.92)) }, ms))
  rep(400)
  window.addEventListener('pointerup', release, { once: true })
  window.addEventListener('pointercancel', release, { once: true })
}
function release() { clearTimeout(timer); timer = 0 }
onBeforeUnmount(release)
const rest = ({ class: _c, style: _s, ...a }) => a
const STEP = 'grid shrink-0 place-items-center self-stretch border-line text-ink-3 transition-colors hover:bg-surface-2 hover:text-ink active:bg-surface-3 disabled:pointer-events-none disabled:opacity-40 dark:hover:bg-surface-3 [&_svg]:!text-current'
</script>
<template>
  <div :class="[INPUT_SHELL, shellSize(size), '!gap-0 !px-0', error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none', $attrs.class]"
    :style="[width && { width }, $attrs.style]">
    <button type="button" tabindex="-1" :aria-label="`Decrease by ${step}`" :aria-controls="$attrs.id || uid" :disabled="locked || atMin"
      :class="[STEP, size === 'sm' ? 'w-8 rounded-l-[7px]' : 'w-9 rounded-l-[7px]', 'border-r']"
      @pointerdown="hold(-1, $event)" @pointerleave="release" @mousedown.prevent @click="$event.detail === 0 && stepBy(-1)"><Icon name="minus" /></button>
    <label :class="['flex min-w-0 flex-1 cursor-text items-center justify-center gap-1', size === 'sm' ? 'px-1.5' : 'px-2']">
      <span v-if="prefix" class="shrink-0 text-[13.5px] text-ink-3">{{ prefix }}</span>
      <input v-bind="rest($attrs)" :id="$attrs.id || uid" :value="text" type="text" inputmode="decimal" role="spinbutton" autocomplete="off"
        :placeholder="placeholder" :disabled="disabled" :readonly="readonly" :style="{ width: inputWidth }"
        :aria-valuenow="model ?? undefined" :aria-valuemin="min" :aria-valuemax="max" :aria-valuetext="valueText" :aria-invalid="error || undefined"
        class="num min-w-0 max-w-full bg-transparent text-center outline-none placeholder:text-ink-4"
        @beforeinput="onBeforeInput" @input="onInput" @keydown="onKey" @blur="commit" />
      <span v-if="suffix" class="shrink-0 text-[13.5px] text-ink-3">{{ suffix }}</span>
    </label>
    <button type="button" tabindex="-1" :aria-label="`Increase by ${step}`" :aria-controls="$attrs.id || uid" :disabled="locked || atMax"
      :class="[STEP, size === 'sm' ? 'w-8 rounded-r-[7px]' : 'w-9 rounded-r-[7px]', 'border-l']"
      @pointerdown="hold(1, $event)" @pointerleave="release" @mousedown.prevent @click="$event.detail === 0 && stepBy(1)"><Icon name="plus" /></button>
  </div>
</template>
