<script setup>
/**
 * A <time> that says how long ago, or how far off, a moment is, and keeps itself current while the page stays open.
 * <RelativeTime at="2026-10-06T09:12" />                                  "8 min ago", "3 h ago", "yesterday", "in 3 days"
 * <RelativeTime at="2026-09-28T16:40" prefix="Updated" :threshold="7" />  "Updated 4 days ago", and past 7 days "Updated 28 Sep"
 * <RelativeTime at="2026-10-09" due :soon="3" />                          "Overdue by 2 days", "Due tomorrow", "Due in 3 weeks"
 * at: an ISO date ('2026-10-09') or date and time ('2026-10-09T06:00'); a Date or a time in ms also work. A date without a time
 *   counts in whole days: it is "today" all day. Minutes are used inside the hour, hours inside the same day, then days, weeks, months, years.
 * format: long (default, "8 min ago", "in 3 days") | short ("8m ago", "in 3d") for a tight column.
 *   (It is not called `style`: Vue reads a static style="short" on a component as CSS and the value never arrives.)
 * threshold: beyond that many days, either way, it shows the date instead ("28 Sep", with the year when it is not this year).
 * prefix: a word in front, "Updated" or "Created". Not used with due.
 * due: deadline wording with a state: overdue (red, alert icon, "Overdue by 2 days"), due soon (amber, clock, within `soon` days,
 *   default 3: "Due today", "Due in 3 h", "Due tomorrow") and later (gray, calendar, "Due in 3 weeks"). Each state has its own
 *   icon and words, so it never depends on colour. The state is also on the element as data-state.
 * The full date and time is the element's title (hover) and its machine-readable `datetime`. Without due it takes the size and colour
 * of the text around it. empty-text: shown when `at` is missing or cannot be read (default "-").
 * Every instance on a page shares one timer (relativeClock.js), which pauses while the tab is hidden. "Now" is the prototype's demo day
 * at the real clock time, as in timeAgo.js. For the same wording outside a component, call describeTime() from relativeClock.js.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { tone as toneOf } from '@/lib/tones'
import { describeTime, useRelativeClock } from './relativeClock'
const props = defineProps({
  at: [String, Number, Date],
  format: { type: String, default: 'long' },
  threshold: Number,
  due: Boolean,
  soon: { type: Number, default: 3 },
  prefix: String,
  emptyText: { type: String, default: '-' },
})
const now = useRelativeClock()
const v = computed(() => describeTime(props.at, now(), { format: props.format, threshold: props.threshold, due: props.due, soon: props.soon, prefix: props.prefix }))
const ICON = { overdue: 'alert-circle', soon: 'clock', later: 'calendar' }
const TONE = { overdue: toneOf('red').text, soon: toneOf('amber').text, later: 'text-ink-3' }
</script>
<template>
  <time v-if="v.valid" :datetime="v.datetime" :title="v.title" :data-state="v.state"
    :class="['num whitespace-nowrap', due && ['inline-flex items-center gap-1 align-middle font-medium [&_svg]:size-3.5', TONE[v.state]]]">
    <Icon v-if="due" :name="ICON[v.state]" />{{ v.text }}
  </time>
  <span v-else class="text-ink-4">{{ emptyText }}</span>
</template>
