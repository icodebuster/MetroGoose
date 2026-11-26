<script setup>
/**
 * One notification row: what happened, when, and whether it has been read. <NotificationList> renders these; use one alone for a single alert in a card.
 * <NotificationItem title="Quote Q20057.01_01 accepted" body="Acme Motors signed off on the island stand." at="2026-10-06T09:12"
 *   icon="check-circle" tone="green" to="/quotes/1" @open="seen" @read="setRead" />
 * Lead visual: avatar (a person's name) or icon with a tone from lib/tones (default: a gray bell).
 * read: false gives the dot, a tint and stronger text. The dot is a button and emits `read` with the new state (true = read),
 * so a read row can be marked unread again; on a read row it appears on hover and focus.
 * The rest of the row is one target: it emits `open`, and it is a link when `to` is set (so it also opens in a new tab).
 * at: Date, ms or a date string, shown as "12 min ago" with the full date on hover. compact: a tighter row with one line of body.
 * Side padding matches where the row usually sits: a Drawer or Modal by default (24px, 16px on a phone), a Popover when compact (16px).
 * Slots: default (rich title: use <b> for names and records), #body, #actions (buttons under the text; they do not open the row).
 */
import Avatar from './Avatar.vue'
import Icon from './Icon.vue'
import { tone as toneOf } from '@/lib/tones'
import { fullWhen, timeAgo } from './timeAgo'
defineProps({
  title: String, body: String, at: [String, Number, Date], read: Boolean, icon: { type: String, default: 'bell' }, tone: String,
  avatar: String, to: String, compact: Boolean,
})
defineEmits(['open', 'read'])
</script>
<template>
  <div :class="['group/notif relative flex min-w-0 items-start gap-3 text-left transition-colors', compact ? 'px-4 py-2.5' : 'px-6 py-3 max-sm:px-4',
    read ? 'hover:bg-surface-2 dark:hover:bg-surface-3' : 'bg-brand-50/50 hover:bg-brand-50']">
    <Avatar v-if="avatar" :name="avatar" :size="compact ? 'sm' : 'md'" :class="compact ? 'mt-0.5' : ''" />
    <div v-else :class="['grid shrink-0 place-items-center', compact ? 'mt-0.5 size-6 rounded-[7px] [&_svg]:size-3.5' : 'size-8 rounded-[9px] [&_svg]:size-[17px]', tone ? toneOf(tone).soft : 'bg-surface-3 text-ink-2']"><Icon :name="icon" /></div>
    <div class="min-w-0 flex-1">
      <!-- The title is the row's one link or button; its ::after stretches over the whole row. -->
      <component :is="to ? 'RouterLink' : 'button'" v-bind="to ? { to } : { type: 'button' }" @click="$emit('open')"
        :class="['block w-full text-left text-[13.5px] leading-[19px] outline-none [overflow-wrap:anywhere] after:absolute after:inset-0 focus-visible:after:shadow-[inset_0_0_0_2px_var(--color-brand-500)] [&_b]:font-semibold [&_b]:text-ink',
          read ? 'font-medium text-ink-2' : 'font-semibold text-ink']">
        <slot>{{ title }}</slot><span v-if="!read" class="sr-only"> (unread)</span>
      </component>
      <p v-if="body || $slots.body" :class="['mt-0.5 text-[13px] leading-[18px] text-ink-3 [overflow-wrap:anywhere]', compact ? 'line-clamp-1' : 'line-clamp-2']"><slot name="body">{{ body }}</slot></p>
      <div v-if="at" class="mt-1 text-xs leading-4 text-ink-4" :title="fullWhen(at)">{{ timeAgo(at) }}</div>
      <div v-if="$slots.actions" class="relative z-[1] mt-2 flex flex-wrap items-center gap-2 empty:hidden"><slot name="actions" /></div>
    </div>
    <button type="button" :aria-label="read ? 'Mark as unread' : 'Mark as read'" :title="read ? 'Mark as unread' : 'Mark as read'" @click="$emit('read', !read)"
      class="relative z-[1] -mr-1.5 grid size-6 shrink-0 place-items-center rounded-full hover:bg-surface-3 focus-visible:focus-ring">
      <i :class="['size-2 rounded-full', read ? 'border-[1.5px] border-ink-4 opacity-0 transition-opacity group-focus-within/notif:opacity-100 group-hover/notif:opacity-100 [@media(hover:none)]:opacity-100' : 'bg-brand-500']" />
    </button>
  </div>
</template>
