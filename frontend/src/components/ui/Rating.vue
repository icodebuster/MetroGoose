<script setup>
/**
 * Star rating: a score out of five (or `max`) for a supplier, a venue, a finished job.
 * <Rating v-model="score" label="Build quality" />   <Rating :model-value="4.5" readonly show-value :count="12" />
 * v-model: a Number from 0 (not rated) to max. Any fraction is drawn (4.3 fills a third of the fifth star), so averages show as they are.
 * allow-half: clicks and arrow keys move in halves. clearable: clicking the current score again clears it to 0.
 * readonly: display only. disabled: greyed out. size: sm (16px) | md (20px, default) | lg (28px). max: number of stars (default 5).
 * show-value: the number beside the stars ("4.5"). count: how many ratings it is the average of ("(12)"). Default slot: your own text after the stars.
 * Keyboard: Left / Right (or Down / Up) step, Home clears, End sets the maximum. label: accessible name (default "Rating").
 */
import { computed, ref } from 'vue'
const props = defineProps({
  max: { type: Number, default: 5 }, readonly: Boolean, disabled: Boolean, allowHalf: Boolean, clearable: Boolean,
  size: { type: String, default: 'md' }, showValue: Boolean, count: Number, label: { type: String, default: 'Rating' },
})
const model = defineModel({ type: Number, default: 0 })
const STAR = '12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2'
const SIZE = { sm: 'size-4', md: 'size-5', lg: 'size-7' }
const TEXT = { sm: 'text-[12.5px]', md: 'text-[13px]', lg: 'text-[15px]' }
const step = computed(() => (props.allowHalf ? 0.5 : 1))
const live = computed(() => !props.readonly && !props.disabled)
const value = computed(() => Math.max(0, Math.min(props.max, Number(model.value) || 0)))
const hover = ref(null)
const shown = computed(() => (hover.value != null ? hover.value : value.value))
const fill = (n) => Math.max(0, Math.min(1, shown.value - (n - 1)))
const num = (v) => (Number.isInteger(v) ? String(v) : v.toFixed(1))
const say = computed(() => (value.value ? `${num(value.value)} out of ${props.max} stars` : 'Not rated'))

function at(e, n) {
  if (!props.allowHalf) return n
  const r = e.currentTarget.getBoundingClientRect()
  return e.clientX - r.left < r.width / 2 ? n - 0.5 : n
}
function set(v) { model.value = Math.max(0, Math.min(props.max, v)) }
function pick(e, n) {
  if (!live.value) return
  const v = at(e, n)
  set(props.clearable && v === value.value ? 0 : v)
  hover.value = null
}
function onKey(e) {
  if (!live.value) return
  const k = e.key
  let v = null
  if (k === 'ArrowRight' || k === 'ArrowUp') v = value.value + step.value
  else if (k === 'ArrowLeft' || k === 'ArrowDown') v = value.value - step.value
  else if (k === 'Home') v = 0
  else if (k === 'End') v = props.max
  else if (/^[0-9]$/.test(k) && Number(k) <= props.max) v = Number(k)
  if (v == null) return
  e.preventDefault()
  // Stepping from a fraction (an average) lands on the grid first.
  set(Math.round(v / step.value) * step.value)
}
</script>
<template>
  <span :class="['inline-flex max-w-full items-center gap-2 align-middle', disabled && 'opacity-50']">
    <span :role="live ? 'slider' : 'img'" :tabindex="live ? 0 : undefined" :aria-label="live ? label : `${label}: ${say}`"
      :aria-valuemin="live ? 0 : undefined" :aria-valuemax="live ? max : undefined" :aria-valuenow="live ? value : undefined" :aria-valuetext="live ? say : undefined"
      :aria-disabled="disabled || undefined" :class="['inline-flex shrink-0 rounded-md outline-none', live && 'focus-visible:focus-ring']" @keydown="onKey" @pointerleave="hover = null">
      <span v-for="n in max" :key="n" :class="['relative block shrink-0', SIZE[size] || SIZE.md, live && 'cursor-pointer', size === 'lg' ? 'px-0.5' : 'px-px']" style="box-sizing: content-box"
        @pointermove="live && (hover = at($event, n))" @click="pick($event, n)">
        <svg viewBox="0 0 24 24" class="block size-full fill-surface-3 text-line-strong dark:fill-surface-3" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><polygon :points="STAR" /></svg>
        <span v-if="fill(n) > 0" class="pointer-events-none absolute inset-y-0 overflow-hidden" :class="size === 'lg' ? 'left-0.5' : 'left-px'" :style="{ width: `calc((100% - ${size === 'lg' ? 4 : 2}px) * ${fill(n)})` }">
          <svg viewBox="0 0 24 24" :class="['block max-w-none fill-current text-amber-500 dark:text-amber-400', SIZE[size] || SIZE.md]" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><polygon :points="STAR" /></svg>
        </span>
      </span>
    </span>
    <span v-if="showValue" :class="['num font-semibold text-ink', TEXT[size] || TEXT.md]">{{ value ? num(value) : '-' }}</span>
    <span v-if="count != null" :class="['text-ink-3', TEXT[size] || TEXT.md]">({{ count }})</span>
    <span v-if="$slots.default" :class="['min-w-0 text-ink-3', TEXT[size] || TEXT.md]"><slot /></span>
  </span>
</template>
