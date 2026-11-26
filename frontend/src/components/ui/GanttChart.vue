<script setup>
/**
 * <GanttChart :cols="['Apr','May','Jun']" :today="1.4" label-header="Task"
 *   :rows="[{ label:'Design', phase:true, start:0, span:2 }, { label:'Concept', indent:true, start:0, span:1, barLabel:'Concept', tone:'blue' }, { label:'Handover', milestone:true, start:2 }]" />
 * start/span are in column units (fractions allowed). tone: teal (default) | blue | violet | amber | gray | red.
 */
import Icon from './Icon.vue'
defineProps({ cols: { type: Array, required: true }, rows: { type: Array, required: true }, today: Number, labelHeader: { type: String, default: 'Task' }, labelWidth: { type: Number, default: 280 }, colWidth: { type: Number, default: 48 } })
const BAR = { teal: 'bg-brand-500 text-on-brand', blue: 'bg-blue-500 text-white', violet: 'bg-violet-500 text-white', amber: 'bg-amber-500 text-white', gray: 'bg-ink-4 text-white', red: 'bg-red-500 text-white', green: 'bg-emerald-500 text-white' }
</script>
<template>
  <div class="grid overflow-hidden rounded-xl border border-line bg-surface" :style="{ gridTemplateColumns: `${labelWidth}px 1fr` }">
    <div class="border-r border-line">
      <div class="flex h-11 items-center border-b border-line bg-surface-2 px-3.5 text-xs font-semibold text-ink-3">{{ labelHeader }}</div>
      <div v-for="(r, i) in rows" :key="i" :class="['flex h-10 items-center gap-2 border-b border-line px-3.5 text-[13px] last:border-b-0 [&_svg]:size-4', r.phase && 'bg-surface-2 font-semibold', r.indent && 'pl-[30px]']">
        <Icon v-if="r.phase" name="chevron-down" /><span class="truncate">{{ r.label }}</span>
        <template v-if="r.right"><span class="flex-1" /><span class="text-xs text-ink-3">{{ r.right }}</span></template>
      </div>
    </div>
    <div class="relative overflow-x-auto">
      <div class="relative" :style="{ minWidth: cols.length * colWidth + 'px' }">
        <span v-if="today != null" class="absolute bottom-0 top-0 z-[2] w-0.5 bg-red-500" :style="{ left: (today / cols.length) * 100 + '%' }" />
        <div class="grid h-11 border-b border-line bg-surface-2" :style="{ gridTemplateColumns: `repeat(${cols.length}, minmax(${colWidth}px, 1fr))` }">
          <div v-for="c in cols" :key="c" class="border-l border-line px-2 py-1.5 text-[11.5px] font-semibold text-ink-3 first:border-l-0">{{ c }}</div>
        </div>
        <div v-for="(r, i) in rows" :key="i" class="relative grid h-10 border-b border-line last:border-b-0" :style="{ gridTemplateColumns: `repeat(${cols.length}, minmax(${colWidth}px, 1fr))` }">
          <span v-for="c in cols" :key="c" class="border-l border-surface-3 first:border-l-0" />
          <span v-if="r.milestone" :class="['absolute top-3 size-4 rotate-45 rounded-[3px]', r.done ? 'bg-emerald-500' : 'bg-amber-500']" :style="{ left: `calc(${(r.start / cols.length) * 100}% - 8px)` }" />
          <span v-else-if="r.span" :class="['absolute flex items-center overflow-hidden whitespace-nowrap px-2 text-[11.5px] font-semibold', r.phase ? 'top-3.5 h-3 rounded-[3px] bg-nav dark:bg-ink-3' : ['top-2.5 h-5 rounded-md', BAR[r.tone || 'teal']]]"
            :style="{ left: (r.start / cols.length) * 100 + '%', width: (r.span / cols.length) * 100 + '%' }">{{ r.phase ? '' : r.barLabel }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
