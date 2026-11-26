<script setup>
/**
 * KPI cards. items: [{ l: label, v: value, h: hint, i: icon, tone, vtone, delta: { v: '4 pts', dir: 'up'|'down' } }]
 * Use the #value-<index> / #hint-<index> slots for rich content.
 */
import Icon from './Icon.vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({ items: { type: Array, required: true }, compact: Boolean, inline: Boolean, cols: Number })
const ICON_TONE = (t) => (t ? toneOf(t).soft : 'bg-surface-3 text-ink-2')
</script>
<template>
  <div :class="['mb-6 grid', inline ? 'gap-0 overflow-hidden rounded-xl border border-line bg-surface shadow-xs' : 'gap-4']"
    :style="{ gridTemplateColumns: `repeat(${cols || items.length}, minmax(0, 1fr))` }">
    <div v-for="(s, i) in items" :key="i"
      :class="['flex min-w-0 items-start gap-3.5 bg-surface', inline ? 'border-l border-line first:border-l-0' : 'rounded-xl border border-line shadow-xs', compact ? 'px-4 py-3' : 'px-[18px] py-4']">
      <div v-if="s.i" :class="['grid size-10 shrink-0 place-items-center rounded-[10px] [&_svg]:size-5', ICON_TONE(s.tone)]"><Icon :name="s.i" /></div>
      <div class="min-w-0">
        <div class="text-[13px] font-medium text-ink-3">{{ s.l }}</div>
        <div :class="['num mt-0.5 font-semibold tracking-[-0.02em]', compact ? 'text-xl leading-7' : 'text-2xl leading-8', s.vtone ? toneOf(s.vtone).text : 'text-ink']">
          <slot :name="`value-${i}`">{{ s.v }}</slot>
        </div>
        <div v-if="s.h || s.delta || $slots[`hint-${i}`]" class="mt-0.5 flex flex-wrap items-center gap-1.5 text-[12.5px] text-ink-3">
          <span v-if="s.delta" :class="['inline-flex items-center gap-0.5 font-semibold [&_svg]:size-3.5', s.delta.dir === 'down' ? 'text-red-700 dark:text-red-300' : 'text-emerald-700 dark:text-emerald-300']">
            <Icon :name="s.delta.dir === 'down' ? 'arrow-down-right' : 'arrow-up-right'" />{{ s.delta.v }}
          </span>
          <slot :name="`hint-${i}`">{{ s.h }}</slot>
        </div>
      </div>
    </div>
  </div>
</template>
