<script setup>
/**
 * A value against a limit as a bar, with an optional target tick. ProgressBar says how far along; Meter says how it compares.
 * <Meter :value="28.8" :max="40" :target="30" label="Margin" :format="(n) => n.toFixed(1) + '%'" />
 * <Meter :value="row.margin" :max="40" :target="30" width="96px" />   bare, for a table cell
 * value, min (0) and max (100). A value past max fills the bar; the figure still shows the real number.
 * target: an ink tick on the bar, named under it when there is a label. format: (n) => string for the figures.
 * tone: teal (default) or any series tone from lib/charts. zones: [{ to, tone, label? }] colours the bar by threshold
 * (a zone covers values below its `to`; the last needs none); the zone's label shows beside the value.
 * label: adds a header row with the name and the value. hint: a line under the bar. size: sm | md (default) | lg.
 * width: a CSS width makes it an inline bar (tables, list rows); without it the bar fills its container.
 * The track is a pale step of the fill colour, so the state reads along the whole bar.
 */
import { computed } from 'vue'
import { seriesClass, zoneOf } from '@/lib/charts'
const props = defineProps({
  value: { type: Number, default: 0 },
  min: { type: Number, default: 0 },
  max: { type: Number, default: 100 },
  target: Number,
  label: String,
  hint: String,
  format: Function,
  tone: { type: String, default: 'teal' },
  zones: Array,
  size: { type: String, default: 'md' },
  width: String,
})
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const frac = (v) => Math.max(0, Math.min(1, (v - props.min) / (props.max - props.min || 1)))
const zone = computed(() => zoneOf(props.value, props.zones))
const cls = computed(() => seriesClass(zone.value?.tone || props.tone).text)
const H = { sm: 'h-1.5', md: 'h-2', lg: 'h-3' }
const say = computed(() => `${fmt(props.value)}${zone.value?.label ? ', ' + zone.value.label : ''}${props.target != null ? `, target ${fmt(props.target)}` : ''}`)
</script>
<template>
  <div :class="['min-w-0', width ? 'inline-block align-middle' : 'w-full']" :style="width && { width }">
    <div v-if="label" class="mb-1.5 flex items-baseline gap-2 text-[13px]">
      <span class="min-w-0 flex-1 truncate font-medium text-ink-2">{{ label }}</span>
      <span v-if="zone?.label" class="text-[12px] text-ink-3">{{ zone.label }}</span>
      <b class="num font-semibold text-ink">{{ fmt(value) }}</b>
    </div>
    <div role="meter" :aria-valuemin="min" :aria-valuemax="max" :aria-valuenow="value" :aria-valuetext="say" :aria-label="label || 'Meter'" :title="label ? undefined : say"
      :class="['relative w-full rounded-full', H[size] || H.md, cls]">
      <i class="absolute inset-0 rounded-full bg-current opacity-[0.16]" />
      <i class="absolute inset-y-0 left-0 rounded-full bg-current transition-[width] duration-300 motion-reduce:transition-none" :style="{ width: frac(value) * 100 + '%' }" />
      <b v-if="target != null" class="absolute -bottom-[3px] -top-[3px] w-0.5 -translate-x-1/2 rounded-full bg-ink shadow-[0_0_0_1.5px_var(--color-surface)]" :style="{ left: frac(target) * 100 + '%' }" />
    </div>
    <div v-if="label && (hint || target != null)" class="mt-1.5 flex items-center gap-2 text-[12px] text-ink-3">
      <span class="min-w-0 flex-1 truncate">{{ hint }}</span>
      <span v-if="target != null" class="inline-flex shrink-0 items-center gap-1"><i class="h-2.5 w-0.5 rounded-full bg-ink" />Target {{ fmt(target) }}</span>
    </div>
  </div>
</template>
