<script setup>
/**
 * Key for a chart: one swatch and name per series, with an optional value.
 * <ChartLegend :items="[{ label: 'Won', tone: 'teal' }, { label: 'Target', tone: 'gray', value: '$4.2M' }]" kind="line" />
 * items: [{ label, tone?, value? }]. Without a tone, items take the series order from lib/charts (teal, violet, amber, blue, orange, gray).
 * kind: square (bars and areas, default) | line (line charts) | dot. vertical: one per row, values right-aligned.
 * toggle: each item becomes a button that shows or hides its series; v-model:hidden is the list of hidden labels.
 * Names and values use text colours; only the swatch carries the series colour.
 */
import { seriesClass, seriesTone } from '@/lib/charts'
const props = defineProps({
  items: { type: Array, required: true },
  kind: { type: String, default: 'square' },
  vertical: Boolean,
  toggle: Boolean,
})
const hidden = defineModel('hidden', { type: Array, default: () => [] })
const isOff = (it) => hidden.value.includes(it.label)
function flip(it) {
  if (!props.toggle) return
  const next = isOff(it) ? hidden.value.filter((l) => l !== it.label) : [...hidden.value, it.label]
  // Never hide the last visible series: an empty chart reads as broken.
  if (next.length >= props.items.length) return
  hidden.value = next
}
const SWATCH = { square: 'size-2.5 rounded-[3px]', line: 'h-0.5 w-3.5 rounded-full', dot: 'size-2 rounded-full' }
</script>
<template>
  <ul :class="['flex min-w-0 text-[12.5px] text-ink-3', vertical ? 'flex-col gap-1' : 'flex-wrap items-center gap-x-4 gap-y-1.5']">
    <li v-for="(it, i) in items" :key="it.label" :class="vertical && 'flex'">
      <component :is="toggle ? 'button' : 'span'" :type="toggle ? 'button' : undefined" :aria-pressed="toggle ? !isOff(it) : undefined" :title="toggle ? (isOff(it) ? `Show ${it.label}` : `Hide ${it.label}`) : undefined" @click="flip(it)"
        :class="['inline-flex min-w-0 items-center gap-1.5 rounded', vertical && 'w-full', toggle && 'px-1 py-0.5 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring', isOff(it) && 'opacity-45']">
        <i :class="['shrink-0', SWATCH[kind] || SWATCH.square, isOff(it) ? 'bg-ink-4' : seriesClass(seriesTone(it, i)).bg]" />
        <span :class="['min-w-0 truncate', isOff(it) && 'line-through']">{{ it.label }}</span>
        <template v-if="it.value != null"><span v-if="vertical" class="flex-1" /><b class="num font-semibold text-ink">{{ it.value }}</b></template>
      </component>
    </li>
  </ul>
</template>
