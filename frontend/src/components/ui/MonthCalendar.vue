<script setup>
/**
 * Month grid (Mon first). <MonthCalendar :days="31" :lead="3" :today="6" :events="{ 6: [{ title: 'Trade show set-up', tone: 'teal' }] }" />
 * lead = blank days before the 1st, prev-days = length of the month before (for the greyed lead-in numbers), today = day number to ring.
 * events: { [day]: [{ title, tone }] }, tone teal | blue | violet | amber | red | green | gray. Slot #day="{ day, events }" to customise a cell.
 */
import { computed } from 'vue'
const props = defineProps({ days: { type: Number, default: 31 }, lead: { type: Number, default: 0 }, prevDays: { type: Number, default: 30 }, today: Number, events: { type: Object, default: () => ({}) }, minHeight: { type: Number, default: 116 } })
const EV = {
  teal: 'bg-brand-50 text-brand-700 border-brand-500',
  blue: 'bg-blue-50 text-blue-700 border-blue-500 dark:bg-blue-500/15 dark:text-blue-300',
  violet: 'bg-violet-50 text-violet-700 border-violet-500 dark:bg-violet-500/15 dark:text-violet-300',
  amber: 'bg-amber-50 text-amber-700 border-amber-500 dark:bg-amber-500/15 dark:text-amber-300',
  red: 'bg-red-50 text-red-700 border-red-500 dark:bg-red-500/15 dark:text-red-300',
  gray: 'bg-surface-3 text-ink-2 border-ink-4',
  green: 'bg-emerald-50 text-emerald-700 border-emerald-500 dark:bg-emerald-500/15 dark:text-emerald-300',
}
const cells = computed(() => {
  const total = Math.ceil((props.lead + props.days) / 7) * 7
  return Array.from({ length: total }, (_, i) => {
    const d = i - props.lead + 1
    const out = d < 1 || d > props.days
    return { d, out, num: d < 1 ? props.prevDays + d : d > props.days ? d - props.days : d, events: out ? [] : props.events[d] || [] }
  })
})
</script>
<template>
  <div class="grid grid-cols-7">
    <div v-for="w in ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']" :key="w" class="truncate border-b border-line bg-surface-2 px-3 py-2.5 text-xs font-semibold text-ink-3 max-sm:px-1.5 max-sm:text-center">{{ w }}</div>
    <div v-for="(c, i) in cells" :key="i" :style="{ minHeight: minHeight + 'px' }"
      :class="['flex min-w-0 flex-col gap-1 border-b border-r border-line p-2 max-sm:p-1 [&:nth-child(7n)]:border-r-0', c.out && 'bg-surface-2']">
      <span :class="['grid size-6 place-items-center rounded-full text-[12.5px] font-semibold', c.out ? 'text-ink-4' : c.d === today ? 'bg-brand-500 text-on-brand' : 'text-ink-2']">{{ c.num }}</span>
      <slot name="day" :day="c.d" :events="c.events">
        <div v-for="(e, j) in c.events" :key="j" :title="e.title" :class="['truncate rounded-[5px] border-l-[3px] px-1.5 py-[3px] text-[11.5px] font-semibold', EV[e.tone || 'teal']]">{{ e.title }}</div>
      </slot>
    </div>
  </div>
</template>
