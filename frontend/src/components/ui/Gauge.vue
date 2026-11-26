<script setup>
/**
 * Half-ring gauge: one value against a limit, with an optional target mark. For a dashboard headline; in rows and tables use Meter.
 * <Gauge :value="82" label="Target attainment" :target="90" :zones="[{ to: 70, tone: 'red', label: 'Behind' }, { to: 90, tone: 'amber', label: 'Close' }, { tone: 'green', label: 'On target' }]" />
 * value, min (0) and max (100). A value past max fills the ring; the figure still shows the real number.
 * format: (n) => string for the centre figure (a percentage when the range is 0 to 100, else the number). label: the line under the figure.
 * tone: teal (default) or any series tone from lib/charts. zones: [{ to, tone, label? }] colours the ring by threshold
 * (a zone covers values below its `to`; the last needs none) and shows the zone's label with an icon, so colour never works alone.
 * target: draws a tick on the ring and "Target 90%" under it. range="false" hides the min and max under the ends.
 * size: width in px (default 200). thickness: ring px (default 14). #default="{ value, zone }" replaces the centre.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { seriesClass, zoneOf } from '@/lib/charts'
const props = defineProps({
  value: { type: Number, default: 0 },
  min: { type: Number, default: 0 },
  max: { type: Number, default: 100 },
  label: String,
  format: Function,
  tone: { type: String, default: 'teal' },
  zones: Array,
  target: Number,
  range: { type: Boolean, default: true },
  size: { type: Number, default: 200 },
  thickness: { type: Number, default: 14 },
})
const isPct = computed(() => props.min === 0 && props.max === 100)
const fmt = (n) => (props.format ? props.format(n) : isPct.value ? Math.round(n) + '%' : Number(n).toLocaleString('en-AU'))
const frac = (v) => Math.max(0, Math.min(1, (v - props.min) / (props.max - props.min || 1)))
const zone = computed(() => zoneOf(props.value, props.zones))
const cls = computed(() => seriesClass(zone.value?.tone || props.tone).text)
const ZONE_ICON = { green: 'check-circle', amber: 'alert-triangle', red: 'alert-circle' }

const PAD = 4
const r = computed(() => (props.size - props.thickness) / 2 - PAD)
const cx = computed(() => props.size / 2)
const cy = computed(() => r.value + props.thickness / 2 + PAD)
const h = computed(() => cy.value + props.thickness / 2 + PAD)
const arc = computed(() => `M${cx.value - r.value} ${cy.value}A${r.value} ${r.value} 0 0 1 ${cx.value + r.value} ${cy.value}`)
const len = computed(() => Math.PI * r.value)
const tick = computed(() => {
  if (props.target == null) return null
  const a = Math.PI * (1 - frac(props.target)), i = r.value - props.thickness / 2 - 3, o = r.value + props.thickness / 2 + 3
  return { x1: cx.value + i * Math.cos(a), y1: cy.value - i * Math.sin(a), x2: cx.value + o * Math.cos(a), y2: cy.value - o * Math.sin(a) }
})
const big = computed(() => Math.max(16, Math.round(props.size * 0.15)) + 'px')
const say = computed(() => `${fmt(props.value)}${zone.value?.label ? ', ' + zone.value.label : ''}${props.target != null ? `, target ${fmt(props.target)}` : ''}`)
</script>
<template>
  <div class="inline-flex max-w-full shrink-0 flex-col" :style="{ width: size + 'px' }" role="meter" :aria-valuemin="min" :aria-valuemax="max" :aria-valuenow="value" :aria-valuetext="say" :aria-label="label || 'Gauge'">
    <div class="relative" :style="{ height: h + 'px' }">
      <svg :width="size" :height="h" :viewBox="`0 0 ${size} ${h}`" :class="['block', cls]" aria-hidden="true">
        <path :d="arc" fill="none" stroke="currentColor" stroke-opacity="0.16" :stroke-width="thickness" stroke-linecap="round" />
        <path v-if="frac(value) > 0" :d="arc" fill="none" stroke="currentColor" :stroke-width="thickness" stroke-linecap="round" :stroke-dasharray="`${frac(value) * len} ${len}`" class="transition-[stroke-dasharray] duration-300 motion-reduce:transition-none" />
        <template v-if="tick">
          <line v-bind="tick" class="stroke-surface" stroke-width="5" stroke-linecap="round" />
          <line v-bind="tick" class="stroke-ink" stroke-width="2" stroke-linecap="round" />
        </template>
      </svg>
      <div class="absolute inset-x-0 bottom-0 flex flex-col items-center px-6 text-center">
        <slot :value="value" :zone="zone">
          <div class="font-semibold leading-none tracking-[-0.02em] text-ink" :style="{ fontSize: big }">{{ fmt(value) }}</div>
          <div v-if="zone?.label" class="mt-1.5 inline-flex items-center gap-1 text-[12px] font-semibold text-ink-2 [&_svg]:size-3.5">
            <Icon :name="zone.icon || ZONE_ICON[zone.tone] || 'info'" :class="cls" />{{ zone.label }}
          </div>
        </slot>
      </div>
    </div>
    <div v-if="range || target != null" class="mt-1 flex items-start justify-between gap-2 text-[11px] leading-4 text-ink-4">
      <span class="num">{{ range ? fmt(min) : '' }}</span>
      <span v-if="target != null" class="inline-flex items-center gap-1 text-ink-3"><i class="h-2.5 w-0.5 rounded-full bg-ink" />Target {{ fmt(target) }}</span>
      <span class="num">{{ range ? fmt(max) : '' }}</span>
    </div>
    <div v-if="label" class="mt-1 text-center text-[12.5px] font-medium text-ink-3">{{ label }}</div>
  </div>
</template>
