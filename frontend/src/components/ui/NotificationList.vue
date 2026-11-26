<script setup>
/**
 * The notification feed: rows grouped by day, an All / Unread switch with the unread count, and "Mark all read". For the bell panel, a drawer or a dashboard card.
 * <NotificationList :items="notifications" v-model:filter="filter" @open="close" @read="setRead" @read-all="readAll" />
 * items: [{ id, title, body?, at, read, icon?, tone?, avatar?, to?, group? }]. The list sorts them newest first; the parent owns them.
 * v-model:filter: all (default) | unread. Without it the list keeps the choice itself.
 * group-by: day (default: Today, Yesterday, Earlier this week, Older) | group (each item's `group`, "Other" when it has none) | none.
 * Emits `open` item when a row is clicked (rows with `to` are links and navigate), `read` { id, read } and `read-all`.
 * Opening an unread row emits `read` { id, read: true } first, so one handler keeps the state right. The dot on a row emits `read` both ways.
 * compact: tighter rows for a narrow panel. loading: skeleton rows instead of the list. empty-text: shown when there are no items at all.
 * #actions="{ item }": extra buttons under a row. They do not open the row.
 * The list has no border or background of its own: put it in a flush Card or Popover, or pull it to the edges of a Drawer (class="-mx-6 -my-5 max-sm:-mx-4").
 * Rows line up with a Drawer's padding (24px, 16px on a phone), and with a Popover's (16px) when compact.
 * The header sticks to the top of whatever scrolls the list, so give a long list a height (a panel body, or max-h-[440px] overflow-y-auto).
 */
import { computed } from 'vue'
import Btn from './Btn.vue'
import EmptyState from './EmptyState.vue'
import NotificationItem from './NotificationItem.vue'
import Segmented from './Segmented.vue'
import Skeleton from './Skeleton.vue'
import { dayBucket, stamp } from './timeAgo'
const props = defineProps({
  items: { type: Array, default: () => [] },
  groupBy: { type: String, default: 'day' },
  compact: Boolean,
  loading: Boolean,
  emptyText: { type: String, default: 'No notifications yet' },
})
const emit = defineEmits(['open', 'read', 'read-all'])
const filter = defineModel('filter', { type: String, default: 'all' })

const sorted = computed(() => props.items.slice().sort((a, b) => stamp(b.at) - stamp(a.at)))
const unread = computed(() => props.items.filter((n) => !n.read).length)
const shown = computed(() => (filter.value === 'unread' ? sorted.value.filter((n) => !n.read) : sorted.value))
const groups = computed(() => {
  if (props.groupBy === 'none') return [{ label: '', items: shown.value }]
  const out = []
  for (const n of shown.value) {
    const label = props.groupBy === 'group' ? n.group || 'Other' : dayBucket(n.at)
    let g = out.find((x) => x.label === label)
    if (!g) out.push((g = { label, items: [] }))
    g.items.push(n)
  }
  return out
})
const tabs = computed(() => [{ key: 'all', label: 'All' }, { key: 'unread', label: unread.value ? `Unread (${unread.value})` : 'Unread' }])
function open(n) {
  if (!n.read) emit('read', { id: n.id, read: true })
  emit('open', n)
}
const PAD = computed(() => (props.compact ? 'px-4' : 'px-6 max-sm:px-4'))
</script>
<template>
  <section aria-label="Notifications" class="min-w-0 text-left">
    <!-- Sticky: inside a scrolling panel (a popover, a drawer) the switch and Mark all read stay in reach. -->
    <header :class="['sticky top-0 z-[2] flex flex-wrap items-center gap-x-2 gap-y-1.5 border-b border-line bg-surface py-2.5', PAD]">
      <Segmented v-model="filter" :items="tabs" size="sm" />
      <span class="min-w-0 flex-1" />
      <Btn size="sm" variant="ghost" icon="check" class="-mr-2" :disabled="!unread || loading" @click="emit('read-all')">Mark all read</Btn>
      <span class="sr-only" role="status">{{ unread }} unread</span>
    </header>

    <div v-if="loading" aria-busy="true" class="divide-y divide-line">
      <div v-for="i in compact ? 4 : 5" :key="i" :class="['flex items-start gap-3', PAD, compact ? 'py-2.5' : 'py-3']">
        <Skeleton variant="rect" class="shrink-0" :width="compact ? '24px' : '32px'" :height="compact ? '24px' : '32px'" label="Loading notifications" />
        <Skeleton :lines="2" class="pt-0.5" label="" />
      </div>
    </div>

    <EmptyState v-else-if="!items.length" icon="bell" :title="emptyText" small />
    <EmptyState v-else-if="!shown.length" icon="check-circle" title="You are all caught up" text="Nothing unread. New activity on your records lands here." small>
      <template #actions><Btn size="sm" @click="filter = 'all'">Show all</Btn></template>
    </EmptyState>

    <template v-else>
      <div v-for="g in groups" :key="g.label" role="group" :aria-label="g.label || undefined">
        <div v-if="g.label" :class="['flex items-center gap-2 pb-1.5 pt-3.5 text-xs font-semibold text-ink-3', PAD]">{{ g.label }}<span class="num font-medium text-ink-4">{{ g.items.length }}</span></div>
        <div class="divide-y divide-line">
          <NotificationItem v-for="n in g.items" :key="n.id" :title="n.title" :body="n.body" :at="n.at" :read="!!n.read" :icon="n.icon" :tone="n.tone" :avatar="n.avatar" :to="n.to" :compact="compact"
            @open="open(n)" @read="(v) => emit('read', { id: n.id, read: v })">
            <template v-if="$slots.actions" #actions><slot name="actions" :item="n" /></template>
          </NotificationItem>
        </div>
      </div>
    </template>
  </section>
</template>
