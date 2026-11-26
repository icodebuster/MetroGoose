<script setup>
/**
 * Stages of a process with how many made it to each, and the conversion between them.
 * <FunnelChart :data="[{ label: 'New', value: 46 }, { label: 'Qualifying', value: 33 }, { label: 'Quoting', value: 18 }, { label: 'Won', value: 10 }]" />
 * data: [{ label, value, sub?, tone? }], in stage order. Bars share one colour (teal) because the order is the message.
 * tone (any series tone from lib/charts) is for telling two funnels apart: set the same tone on every stage of one of them.
 * Each row shows the value and its share of the first stage. Between rows: the conversion from the stage before.
 * rates: show the step conversions (default on). flag-drop: marks the weakest step in amber. overall: the summary line under the chart.
 * centered: bars are centred to draw the classic funnel shape. format: (n) => string for values. label-width: px of the label column.
 * clickable: rows become buttons and emit `select` with the stage. Under about 450px wide the label moves above its bar.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { seriesClass } from '@/lib/charts'
const props = defineProps({
  data: { type: Array, required: true },
  format: Function,
  rates: { type: Boolean, default: true },
  flagDrop: Boolean,
  overall: { type: Boolean, default: true },
  centered: Boolean,
  labelWidth: { type: Number, default: 140 },
  clickable: Boolean,
  emptyText: { type: String, default: 'No data yet' },
})
const emit = defineEmits(['select'])
const fmt = (n) => (props.format ? props.format(n) : Number(n).toLocaleString('en-AU'))
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0)
const first = computed(() => Math.max(0, Number(props.data[0]?.value) || 0))
const top = computed(() => Math.max(...props.data.map((d) => Number(d.value) || 0), 0))
const rows = computed(() => props.data.map((d, i) => {
  const v = Math.max(0, Number(d.value) || 0)
  const prev = i ? Math.max(0, Number(props.data[i - 1].value) || 0) : null
  return { ...d, i, v, w: top.value ? Math.max(v ? 1 : 0, (v / top.value) * 100) : 0, of: pct(v, first.value), step: prev ? pct(v, prev) : null, prevLabel: i ? props.data[i - 1].label : '', bg: seriesClass(d.tone || 'teal').bg }
}))
const worst = computed(() => {
  const steps = rows.value.filter((r) => r.step != null)
  return props.flagDrop && steps.length > 1 ? steps.reduce((a, b) => (b.step < a.step ? b : a)).i : -1
})
const last = computed(() => rows.value[rows.value.length - 1])
</script>
<template>
  <div class="@container min-w-0" :style="{ '--lw': labelWidth + 'px' }">
    <p v-if="!top" class="rounded-lg bg-surface-2 px-3 py-6 text-center text-[13px] text-ink-4">{{ emptyText }}</p>
    <ol v-else class="flex flex-col">
      <li v-for="r in rows" :key="r.label">
        <div v-if="rates && r.step != null" class="grid grid-cols-1 py-0.5 @md:grid-cols-[var(--lw)_minmax(0,1fr)] @md:gap-x-3">
          <span class="@max-md:hidden" />
          <span :class="['inline-flex items-center gap-1 text-[12px] [&_svg]:size-3.5', worst === r.i ? 'font-semibold text-amber-700 dark:text-amber-300' : 'text-ink-3', centered && '@md:justify-center']">
            <Icon :name="worst === r.i ? 'alert-triangle' : 'arrow-down'" />
            <b class="num font-semibold">{{ r.step }}%</b> of {{ r.prevLabel }} moved on<template v-if="worst === r.i">: the biggest drop</template>
          </span>
        </div>
        <component :is="clickable ? 'button' : 'div'" :type="clickable ? 'button' : undefined" :title="`${r.label}: ${fmt(r.v)} (${r.of}% of ${rows[0].label})`" @click="clickable && emit('select', data[r.i])"
          :class="['grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1.5 rounded-lg py-1.5 text-left text-[13px] @md:grid-cols-[var(--lw)_minmax(0,1fr)_auto]', clickable && 'hover:bg-surface-2 focus-visible:focus-ring dark:hover:bg-surface-3']">
          <span class="min-w-0">
            <span class="block truncate font-medium text-ink-2">{{ r.label }}</span>
            <span v-if="r.sub" class="block truncate text-[12px] text-ink-3">{{ r.sub }}</span>
          </span>
          <span class="num min-w-[84px] whitespace-nowrap text-right @md:order-3">
            <b class="font-semibold text-ink">{{ fmt(r.v) }}</b><span class="ml-1.5 inline-block w-9 text-ink-3">{{ r.of }}%</span>
          </span>
          <span :class="['col-span-2 flex h-6 overflow-hidden rounded bg-surface-3 @md:order-2 @md:col-span-1', centered && 'justify-center']">
            <i :class="['block h-full', r.bg, centered ? 'rounded' : 'rounded-r']" :style="{ width: r.w + '%' }" />
          </span>
        </component>
      </li>
    </ol>
    <p v-if="overall && top && rows.length > 1" class="mt-3 border-t border-line pt-3 text-[12.5px] text-ink-3">
      Overall conversion <b class="num font-semibold text-ink">{{ pct(last.v, first) }}%</b>: {{ fmt(first) }} {{ rows[0].label.toLowerCase() }} to {{ fmt(last.v) }} {{ last.label.toLowerCase() }}
    </p>
  </div>
</template>
