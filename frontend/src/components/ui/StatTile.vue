<script setup>
/**
 * One headline number with its change and trend. Use a row of these where StatGrid's plain cards need a sparkline or a link.
 * <StatTile label="New leads" value="38" delta="27%" hint="vs the 12 weeks before" :trend="[14, 18, 15, 22, 19, 26, 24, 31, 28, 34, 30, 38]" />
 * label and value (already formatted: "$1.24M", "24.8%"). delta: the change as text, with delta-dir up (default) | down | flat.
 * good: whether this change is good news. It defaults to "up is good"; pass :good="false" for costs or overdue counts going up.
 * hint: muted text after the delta ("vs September"). trend: number[] drawn as a sparkline; trend-labels and format feed its hover.
 * trend-tone: teal (default) or any Sparkline tone. icon + tone: an icon tile on the left, as in StatGrid.
 * to: makes the whole tile a link. loading: shows placeholders in the same layout, so the page does not jump.
 * The default slot replaces the value; #footer adds a row under the tile (a meter, a link).
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import Sparkline from './Sparkline.vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({
  label: { type: String, required: true },
  value: [String, Number],
  delta: String,
  deltaDir: { type: String, default: 'up' },
  good: { type: Boolean, default: undefined },
  hint: String,
  trend: Array,
  trendTone: { type: String, default: 'teal' },
  trendLabels: Array,
  format: Function,
  icon: String,
  tone: String,
  to: String,
  loading: Boolean,
})
const isGood = computed(() => props.good ?? props.deltaDir === 'up')
const DELTA_ICON = { up: 'arrow-up-right', down: 'arrow-down-right', flat: 'minus' }
const deltaClass = computed(() => (props.deltaDir === 'flat' ? 'text-ink-3' : isGood.value ? 'text-emerald-700 dark:text-emerald-300' : 'text-red-700 dark:text-red-300'))
</script>
<template>
  <component :is="to ? 'RouterLink' : 'div'" :to="to" :aria-busy="loading || undefined"
    :class="['block min-w-0 rounded-xl border border-line bg-surface px-[18px] py-4 shadow-xs', to && 'transition hover:border-brand-200 hover:shadow-md focus-visible:focus-ring']">
    <div class="flex min-w-0 items-start gap-3.5">
      <div v-if="icon" :class="['grid size-10 shrink-0 place-items-center rounded-[10px] [&_svg]:size-5', tone ? toneOf(tone).soft : 'bg-surface-3 text-ink-2']"><Icon :name="icon" /></div>
      <div class="min-w-0 flex-1">
        <div class="flex items-center gap-1.5 text-[13px] font-medium text-ink-3">
          <span class="min-w-0 truncate">{{ label }}</span>
          <Icon v-if="to" name="arrow-up-right" class="!size-3.5 shrink-0 text-ink-4" />
        </div>
        <!-- A narrow tile drops the sparkline under the value instead of squeezing the number. -->
        <div class="mt-0.5 flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
          <div v-if="loading" class="my-1 h-6 w-24 animate-pulse rounded-md bg-surface-3 motion-reduce:animate-none" />
          <div v-else class="min-w-0 max-w-full truncate text-2xl font-semibold leading-8 tracking-[-0.02em] text-ink"><slot>{{ value ?? '-' }}</slot></div>
          <template v-if="trend">
            <div v-if="loading" class="h-8 w-[104px] shrink-0 animate-pulse rounded-md bg-surface-3 motion-reduce:animate-none" />
            <Sparkline v-else-if="trend.length" :data="trend" :tone="trendTone" area :labels="trendLabels" :format="format" :width="104" :height="32" class="shrink-0" :label="`${label} trend`" />
          </template>
        </div>
        <div v-if="loading" class="mt-1.5 h-3.5 w-32 animate-pulse rounded bg-surface-3 motion-reduce:animate-none" />
        <div v-else-if="delta || hint" class="mt-1 flex flex-wrap items-center gap-x-1.5 text-[12.5px] text-ink-3">
          <span v-if="delta" :class="['inline-flex items-center gap-0.5 font-semibold [&_svg]:size-3.5', deltaClass]"><Icon :name="DELTA_ICON[deltaDir] || DELTA_ICON.up" />{{ delta }}</span>
          <span v-if="hint">{{ hint }}</span>
        </div>
      </div>
    </div>
    <div v-if="$slots.footer" class="mt-3 border-t border-line pt-3"><slot name="footer" /></div>
  </component>
</template>
