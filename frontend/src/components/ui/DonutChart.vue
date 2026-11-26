<script setup>
/**
 * Part-to-whole ring with a legend. Best for 2 to 6 segments; use bars to compare close values.
 * <DonutChart :data="[{ label: 'Expo', value: 412000, tone: 'blue' }, ...]" label="Pipeline" :format="money" />
 * data: [{ label, value, tone? }]. tone: teal | violet | amber | blue | orange | green | red | gray (lib/tones names).
 * Without tones, segments take teal, violet, amber, blue, orange, gray in that order (checked for colour-blind separation).
 * The centre shows the total and `label`; hovering or focusing a segment or legend row shows that segment instead.
 * #center="{ total, active }" replaces the centre. format: (n) => string for values. size: px (default 168). thickness: ring px.
 * legend: right (default, wraps under on narrow screens) | bottom | none. All-zero data shows an empty ring and `empty-text`.
 */
import { computed, ref } from 'vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({
  data: { type: Array, required: true },
  label: { type: String, default: 'Total' },
  size: { type: Number, default: 168 },
  thickness: { type: Number, default: 20 },
  legend: { type: String, default: 'right' },
  format: Function,
  emptyText: { type: String, default: 'No data yet' },
})
const ORDER = ['teal', 'violet', 'amber', 'blue', 'orange', 'gray']
const STROKE = {
  teal: 'stroke-brand-500', violet: 'stroke-violet-500', amber: 'stroke-amber-500 dark:stroke-amber-600', blue: 'stroke-blue-500',
  orange: 'stroke-orange-500 dark:stroke-orange-600', green: 'stroke-emerald-500', red: 'stroke-red-500', gray: 'stroke-gray-400 dark:stroke-gray-500',
}
const DOT = { amber: 'bg-amber-500 dark:bg-amber-600', orange: 'bg-orange-500 dark:bg-orange-600', gray: 'bg-gray-400 dark:bg-gray-500' }
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))

const PAD = 3 // room for the hovered segment to grow
const r = computed(() => (props.size - props.thickness) / 2 - PAD)
const C = computed(() => 2 * Math.PI * r.value)
const total = computed(() => props.data.reduce((s, d) => s + Math.max(0, Number(d.value) || 0), 0))
const segs = computed(() => {
  let at = 0
  const shown = props.data.filter((d) => (Number(d.value) || 0) > 0).length
  return props.data.map((d, i) => {
    const v = Math.max(0, Number(d.value) || 0)
    const len = total.value ? (v / total.value) * C.value : 0
    // A 2px gap on the surface between touching segments (none when one segment fills the ring).
    const gap = shown > 1 && len > 0 ? Math.min(2, len / 2) : 0
    const t = d.tone || ORDER[i % ORDER.length]
    const s = { ...d, i, v, t, pct: total.value ? (v / total.value) * 100 : 0, dash: `${Math.max(0, len - gap)} ${C.value}`, offset: -at }
    at += len
    return s
  })
})
const active = ref(null)
const act = computed(() => (active.value == null ? null : segs.value[active.value]))
const pctText = (p) => (p > 0 && p < 1 ? '<1%' : Math.round(p) + '%')
const summary = computed(() => `${props.label}: ${fmt(total.value)}. ` + segs.value.map((s) => `${s.label} ${fmt(s.v)} (${pctText(s.pct)})`).join(', '))
const big = computed(() => Math.max(15, Math.round(props.size * 0.12)) + 'px')
</script>
<template>
  <div :class="['flex min-w-0 items-center gap-x-8 gap-y-5', legend === 'bottom' ? 'flex-col items-center' : 'flex-wrap']">
    <div class="relative shrink-0" :style="{ width: size + 'px', height: size + 'px' }">
      <svg :width="size" :height="size" :viewBox="`0 0 ${size} ${size}`" role="img" :aria-label="summary" class="-rotate-90">
        <circle v-if="!total" :cx="size / 2" :cy="size / 2" :r="r" fill="none" :stroke-width="thickness" class="stroke-surface-3" />
        <circle v-for="s in segs" v-show="s.v > 0" :key="s.i" :cx="size / 2" :cy="size / 2" :r="r" fill="none"
          :stroke-width="active === s.i ? thickness + 5 : thickness" :stroke-dasharray="s.dash" :stroke-dashoffset="s.offset"
          :class="[STROKE[s.t] || STROKE.gray, 'cursor-pointer transition-[opacity,stroke-width] duration-150 motion-reduce:transition-none', active != null && active !== s.i && 'opacity-30']"
          @pointerenter="active = s.i" @pointerleave="active = null" />
      </svg>
      <div class="pointer-events-none absolute inset-0 grid place-items-center text-center" aria-hidden="true">
        <slot name="center" :total="total" :active="act">
          <div class="max-w-[70%]">
            <div class="num truncate font-semibold leading-tight tracking-[-0.02em] text-ink" :style="{ fontSize: big }">{{ !total ? '0' : act ? fmt(act.v) : fmt(total) }}</div>
            <div class="mt-0.5 truncate text-[12px] text-ink-3">{{ !total ? emptyText : act ? `${act.label}, ${pctText(act.pct)}` : label }}</div>
          </div>
        </slot>
      </div>
    </div>
    <ul v-if="legend !== 'none'" :class="['flex min-w-0 flex-col gap-0.5 text-[13px]', legend === 'bottom' ? 'w-full max-w-[280px]' : 'min-w-[200px] flex-1']">
      <li v-for="s in segs" :key="s.i" tabindex="0" @pointerenter="active = s.i" @pointerleave="active = null" @focus="active = s.i" @blur="active = null"
        :class="['flex items-center gap-2.5 rounded-md px-2 py-1.5 outline-none transition-opacity focus-visible:focus-ring', active === s.i ? 'bg-surface-3' : '', active != null && active !== s.i && 'opacity-50']">
        <i :class="['size-2.5 shrink-0 rounded-full', DOT[s.t] || toneOf(s.t).dot]" />
        <span class="min-w-0 flex-1 truncate text-ink-2">{{ s.label }}</span>
        <span class="num font-semibold text-ink">{{ fmt(s.v) }}</span>
        <span class="num w-10 text-right text-ink-3">{{ pctText(s.pct) }}</span>
      </li>
    </ul>
  </div>
</template>
