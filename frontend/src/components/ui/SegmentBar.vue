<script setup>
/**
 * One whole split into parts, as a single bar. Use it instead of a donut for up to 6 parts.
 * <SegmentBar :data="[{ label: 'Labour', value: 64200 }, { label: 'Materials', value: 48900 }, { label: 'Freight', value: 9600 }]" :format="moneyShort" />
 * data: [{ label, value, tone? }]. Without tones, parts take the series order in lib/charts (teal, violet, amber, blue, orange, gray).
 * size: tall (default, 28px, prints each part's share inside its block where it fits) | thin (8px, no text) | xs (4px, for table rows).
 * show: share (default) | value: what a tall block prints. format: (n) => string for values.
 * legend: bottom (default) | none. The legend lists every part with its value and share, so nothing is only on hover.
 * total + total-label: a line above the bar ("Cost to date  $148,700"). empty-text shows when every value is zero.
 * Hover or tab to a part to see its name, value and share. A part at zero draws nothing.
 */
import { computed, ref } from 'vue'
import { seriesClass, seriesTone, textWidth, useWidth } from '@/lib/charts'
const props = defineProps({
  data: { type: Array, required: true },
  size: { type: String, default: 'tall' },
  show: { type: String, default: 'share' },
  format: Function,
  legend: { type: String, default: 'bottom' },
  total: Boolean,
  totalLabel: { type: String, default: 'Total' },
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: W } = useWidth(480)
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const sum = computed(() => props.data.reduce((s, d) => s + Math.max(0, Number(d.value) || 0), 0))
const pctText = (p) => (p > 0 && p < 1 ? '<1%' : Math.round(p) + '%')
const GAP = 2
const parts = computed(() => {
  const live = props.data.filter((d) => (Number(d.value) || 0) > 0).length
  const room = W.value - GAP * Math.max(0, live - 1)
  return props.data.map((d, i) => {
    const v = Math.max(0, Number(d.value) || 0)
    const pct = sum.value ? (v / sum.value) * 100 : 0
    const tone = seriesTone(d, i)
    const text = props.show === 'value' ? fmt(v) : pctText(pct)
    // Print inside the block only when the text fits with padding; otherwise the legend carries it.
    const fits = props.size === 'tall' && (pct / 100) * room >= textWidth(text, 7) + 16
    return { ...d, i, v, pct, tone, c: seriesClass(tone), text, fits }
  })
})
const active = ref(null)
const act = computed(() => (active.value == null ? null : parts.value[active.value]))
const H = { tall: 'h-7', thin: 'h-2', xs: 'h-1' }
const tall = computed(() => props.size === 'tall' || !H[props.size])
const summary = computed(() => (sum.value ? `${props.totalLabel} ${fmt(sum.value)}: ` + parts.value.filter((p) => p.v).map((p) => `${p.label} ${fmt(p.v)} (${pctText(p.pct)})`).join(', ') : props.emptyText))
</script>
<template>
  <div class="w-full min-w-0">
    <div v-if="total" class="mb-2 flex items-baseline gap-2 text-[13px]">
      <span class="text-ink-3">{{ act ? act.label : totalLabel }}</span><span class="flex-1" />
      <b class="num font-semibold text-ink">{{ act ? `${fmt(act.v)} · ${pctText(act.pct)}` : fmt(sum) }}</b>
    </div>
    <div ref="el" role="img" :aria-label="summary" :class="['flex w-full', H[size] || H.tall, tall ? 'gap-0.5' : 'gap-0.5 overflow-hidden rounded-full']">
      <div v-if="!sum" :class="['w-full bg-surface-3', tall ? 'rounded' : 'rounded-full']" />
      <template v-for="p in parts" :key="p.i">
        <div v-if="p.v > 0" tabindex="0" :title="`${p.label}: ${fmt(p.v)} (${pctText(p.pct)})`" :style="{ flex: `${p.v} 1 0%` }"
          :class="['flex min-w-[3px] items-center outline-none transition-opacity duration-150 focus-visible:focus-ring motion-reduce:transition-none', p.c.bg, tall && 'rounded px-2', active != null && active !== p.i && 'opacity-40']"
          @pointerenter="active = p.i" @pointerleave="active = null" @focus="active = p.i" @blur="active = null">
          <span v-if="p.fits" :class="['num truncate text-[12px] font-semibold leading-none', p.c.on]">{{ p.text }}</span>
        </div>
      </template>
    </div>
    <div v-if="!sum && legend === 'none'" class="mt-1.5 text-[12.5px] text-ink-4">{{ emptyText }}</div>
    <ul v-if="legend !== 'none'" class="mt-2.5 flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-ink-3">
      <li v-for="p in parts" :key="p.i" :class="['inline-flex min-w-0 items-center gap-1.5 transition-opacity', active != null && active !== p.i && 'opacity-45']"
        @pointerenter="active = p.i" @pointerleave="active = null">
        <i :class="['size-2.5 shrink-0 rounded-[3px]', p.c.bg]" />
        <span class="min-w-0 truncate">{{ p.label }}</span>
        <b class="num font-semibold text-ink">{{ fmt(p.v) }}</b>
        <span v-if="sum && !(p.fits && show === 'share')" class="num text-ink-4">{{ pctText(p.pct) }}</span>
      </li>
    </ul>
  </div>
</template>
