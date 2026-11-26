<script setup>
/**
 * A live two-way conversation: bubbles, day separators, delivery state, a typing indicator and a box to write in.
 * <ChatThread :messages="messages" me="Alex Taylor" :typing="typing" class="h-[480px]" @send="send" @retry="retry" />
 * For comments on a record (replies, @mentions, resolve) use CommentThread.
 * messages: [{ id, from, at, text?, status?, attachments?: [{ name, meta, href? }] }], oldest first. at: Date, ms or a date string.
 *   status, for your own messages: sending | sent | read | failed. It prints under the last bubble of a run; a failed message always shows it, with Retry.
 * me: the current user's name. Their messages sit on the right in the brand colour; everyone else is on the left with an avatar and a name.
 * Messages from one sender within `group-minutes` (default 5) of each other share one header. A line marks each new day (Today, Yesterday, a date).
 * typing: a name, or a list of names, of the people writing now. unread-from: the id of the first unread message; "N new messages" is drawn above it
 *   and the thread opens there instead of at the end.
 * The parent owns the list. The thread only emits:
 *   send { text }    the text is trimmed; add the message to the list yourself (status 'sending', then 'sent')
 *   retry message    Retry was pressed on a failed message
 *   attach           the paperclip was pressed (shown with the `attach` prop)
 * Writing: Enter sends, Shift + Enter starts a new line, and Send is off while the box is empty. v-model:draft holds the text if the page needs it.
 * Scrolling: the thread stays at the newest message. If the reader has scrolled up, a message from someone else does not move it; a
 *   "New messages" button appears and jumps to the end. Your own message always scrolls to the end.
 * Height: the thread fills its parent and scrolls inside it, so give it a height (class="h-[480px]") or put it in a flex column.
 * readonly: no box to write in. disabled: the box is locked (the conversation is closed). placeholder, empty-text, label (names the conversation for screen readers).
 * Slots: #header (a bar above the messages: who you are talking to), #empty. Exposes scrollToEnd() and focus().
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import Avatar from './Avatar.vue'
import FileChip from './FileChip.vue'
import Icon from './Icon.vue'
import { TODAY, addDays, fmtLong, sameDay } from '@/lib/dates'
import { toDate } from './timeAgo'
const props = defineProps({
  messages: { type: Array, default: () => [] },
  me: String,
  typing: { type: [String, Array], default: () => [] },
  unreadFrom: { type: [String, Number], default: null },
  groupMinutes: { type: Number, default: 5 },
  attach: Boolean,
  readonly: Boolean,
  disabled: Boolean,
  placeholder: { type: String, default: 'Write a message...' },
  emptyText: { type: String, default: 'No messages yet. Say hello.' },
  label: { type: String, default: 'Conversation' },
})
const emit = defineEmits(['send', 'retry', 'attach'])
const draft = defineModel('draft', { type: String, default: '' })

const mine = (m) => !!props.me && m.from === props.me
const clock = (d) => (d ? `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')} ${d.getHours() < 12 ? 'am' : 'pm'}` : '')
const dayLabel = (d) => (sameDay(d, TODAY) ? 'Today' : sameDay(d, addDays(TODAY, -1)) ? 'Yesterday' : fmtLong(d))

/** The list as it is drawn: day lines, the unread line, and runs of messages from one sender. */
const rows = computed(() => {
  const out = []
  let run = null, lastDay = null, lastAt = null
  const unreadAt = props.unreadFrom == null ? -1 : props.messages.findIndex((m) => m.id === props.unreadFrom)
  props.messages.forEach((m, i) => {
    const d = toDate(m.at)
    if (d && (!lastDay || !sameDay(d, lastDay))) { out.push({ kind: 'day', key: 'd' + i, label: dayLabel(d) }); lastDay = d; run = null }
    if (i === unreadAt) { out.push({ kind: 'unread', key: 'unread', count: props.messages.length - i }); run = null }
    const gap = d && lastAt ? (d - lastAt) / 60000 : 0
    if (!run || run.from !== m.from || gap > props.groupMinutes || gap < 0) {
      run = { kind: 'run', key: 'r' + m.id, from: m.from, mine: mine(m), time: clock(d), messages: [] }
      out.push(run)
    }
    run.messages.push(m)
    lastAt = d
  })
  return out
})
const typingNames = computed(() => (Array.isArray(props.typing) ? props.typing : props.typing ? [props.typing] : []).filter(Boolean))
const typingText = computed(() => {
  const n = typingNames.value
  return !n.length ? '' : n.length === 1 ? `${n[0]} is typing` : n.length === 2 ? `${n[0]} and ${n[1]} are typing` : `${n.length} people are typing`
})
const STATUS = { sending: 'Sending...', sent: 'Sent', read: 'Read', failed: 'Not sent.' }
/** Delivery state shows once per run, under its last bubble, and under any message that failed. */
const showStatus = (run, i) => run.mine && STATUS[run.messages[i].status] && (i === run.messages.length - 1 || run.messages[i].status === 'failed')

// Scrolling
const scroller = ref(null)
const atEnd = ref(true)
const fresh = ref(0) // messages that arrived while the reader was scrolled up
const quiet = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
function scrollToEnd(smooth = false) {
  const el = scroller.value
  if (!el) return
  el.scrollTo({ top: el.scrollHeight, behavior: smooth && !quiet() ? 'smooth' : 'auto' })
  atEnd.value = true
  fresh.value = 0
}
function onScroll() {
  const el = scroller.value
  atEnd.value = el.scrollHeight - el.scrollTop - el.clientHeight < 32
  if (atEnd.value) fresh.value = 0
}
onMounted(() => {
  const el = scroller.value
  const mark = el?.querySelector('[data-chat-unread]')
  // offsetTop is measured from the scroller, which is the positioned parent.
  if (mark) { el.scrollTop = Math.max(0, mark.offsetTop - 12); onScroll() } else scrollToEnd()
})
watch(() => [props.messages.length, props.messages[props.messages.length - 1]?.id], ([n, id], [was, wasId]) => {
  const added = n > was || (n === was && id !== wasId)
  if (!added) return
  const last = props.messages[n - 1]
  if (atEnd.value || (last && mine(last))) nextTick(() => scrollToEnd())
  else fresh.value += Math.max(1, n - was)
})
// The typing bubble and a status line add height too: keep the end in view if the reader is there.
watch(() => [typingNames.value.length, props.messages.map((m) => m.status).join()], () => { if (atEnd.value) nextTick(() => scrollToEnd()) })

// Composer
const box = ref(null)
const canSend = computed(() => !props.disabled && draft.value.trim().length > 0)
function grow() {
  const el = box.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 132) + 'px'
}
watch(draft, () => nextTick(grow))
function send() {
  if (!canSend.value) return
  emit('send', { text: draft.value.trim() })
  draft.value = ''
  nextTick(() => { grow(); box.value?.focus() })
}
function onKey(e) {
  // isComposing: Enter that confirms a word in a Chinese, Japanese or Korean input method must not send.
  if (e.key !== 'Enter' || e.shiftKey || e.isComposing) return
  e.preventDefault()
  send()
}
defineExpose({ scrollToEnd, focus: () => box.value?.focus() })
</script>
<template>
  <section :aria-label="label" data-chat class="relative flex min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-line bg-surface">
    <header v-if="$slots.header" class="flex min-w-0 shrink-0 items-center gap-3 border-b border-line px-4 py-2.5"><slot name="header" /></header>

    <div class="relative flex min-h-0 flex-1 flex-col">
      <div ref="scroller" role="log" aria-live="polite" :aria-label="`${label}: messages`" tabindex="0" data-chat-scroll
        class="relative min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 py-3 outline-none scrollbar-thin focus-visible:shadow-[inset_0_0_0_2px_var(--color-brand-500)] sm:px-4" @scroll.passive="onScroll">
        <div v-if="!messages.length && !typingNames.length" class="grid h-full place-items-center px-4 py-8 text-center text-[13px] text-ink-3">
          <slot name="empty"><div><span class="mx-auto mb-2 grid size-10 place-items-center rounded-full bg-surface-3 text-ink-3"><Icon name="message" /></span>{{ emptyText }}</div></slot>
        </div>
        <template v-for="r in rows" :key="r.key">
          <div v-if="r.kind === 'day'" role="separator" data-chat-day class="my-3 flex items-center gap-3 text-[12px] font-semibold text-ink-3 first:mt-0">
            <span class="h-px flex-1 bg-line" />{{ r.label }}<span class="h-px flex-1 bg-line" />
          </div>
          <div v-else-if="r.kind === 'unread'" role="separator" data-chat-unread class="my-3 flex items-center gap-3 text-[12px] font-semibold text-brand-700">
            <span class="h-px flex-1 bg-brand-300" />{{ r.count }} new {{ r.count === 1 ? 'message' : 'messages' }}<span class="h-px flex-1 bg-brand-300" />
          </div>
          <div v-else data-chat-run :data-mine="r.mine" :class="['mt-3 flex min-w-0 gap-2 first:mt-0', r.mine && 'flex-row-reverse']">
            <Avatar v-if="!r.mine" :name="r.from || '?'" size="sm" class="mt-[22px]" />
            <div :class="['flex min-w-0 max-w-[85%] flex-col gap-1 sm:max-w-[75%]', r.mine ? 'items-end' : 'items-start']">
              <div class="flex max-w-full items-baseline gap-2 px-1 text-[12px] leading-[18px]">
                <b v-if="!r.mine" class="min-w-0 truncate font-semibold text-ink-2">{{ r.from }}</b>
                <span v-else class="sr-only">You</span>
                <span class="shrink-0 text-ink-4" data-chat-time>{{ r.time }}</span>
              </div>
              <template v-for="(m, i) in r.messages" :key="m.id">
                <div v-if="m.text" :data-chat-message="m.id" :data-status="m.status"
                  :class="['max-w-full whitespace-pre-wrap rounded-2xl px-3 py-2 text-[13.5px] leading-5 [overflow-wrap:anywhere]',
                    r.mine ? 'rounded-br-md bg-brand-500 text-on-brand selection:bg-on-brand/30' : 'rounded-bl-md bg-surface-3 text-ink',
                    m.status === 'sending' && 'opacity-70', m.status === 'failed' && 'opacity-60']">{{ m.text }}</div>
                <!-- The column is capped at a share of the thread, so a long file name is cut instead of widening it. -->
                <div v-if="m.attachments?.length" :class="['flex max-w-full min-w-0 flex-col gap-1', r.mine ? 'items-end' : 'items-start']">
                  <FileChip v-for="f in m.attachments" :key="f.name" :name="f.name" :meta="f.meta" :href="f.href" />
                </div>
                <div v-if="showStatus(r, i)" :data-chat-status="m.status" :class="['flex items-center gap-1 px-1 text-[12px] leading-4 [&_svg]:size-3', m.status === 'failed' ? 'text-red-700 dark:text-red-300' : m.status === 'read' ? 'text-brand-700' : 'text-ink-4']">
                  <Icon :name="m.status === 'failed' ? 'alert-circle' : m.status === 'sending' ? 'clock' : m.status === 'read' ? 'eye' : 'check'" />{{ STATUS[m.status] }}
                  <button v-if="m.status === 'failed'" type="button" class="rounded font-semibold underline underline-offset-2 hover:text-ink focus-visible:focus-ring" @click="emit('retry', m)">Retry</button>
                </div>
              </template>
            </div>
          </div>
        </template>
        <div v-if="typingNames.length" data-chat-typing class="mt-3 flex items-end gap-2 first:mt-0">
          <Avatar :name="typingNames[0]" size="sm" />
          <div class="flex h-9 items-center gap-1 rounded-2xl rounded-bl-md bg-surface-3 px-3.5" :title="typingText">
            <span v-for="n in 3" :key="n" aria-hidden="true" class="size-1.5 animate-bounce rounded-full bg-ink-3 motion-reduce:animate-none" :style="{ animationDelay: (n - 1) * 150 + 'ms' }" />
            <span class="sr-only">{{ typingText }}</span>
          </div>
        </div>
      </div>
      <button v-if="fresh > 0" type="button" data-chat-jump
        class="absolute bottom-3 left-1/2 inline-flex -translate-x-1/2 items-center gap-1.5 whitespace-nowrap rounded-full bg-brand-500 py-1.5 pl-3 pr-2.5 text-[12.5px] font-semibold text-on-brand shadow-lg hover:bg-brand-600 focus-visible:focus-ring [&_svg]:size-3.5"
        @click="scrollToEnd(true)">{{ fresh === 1 ? 'New message' : `${fresh} new messages` }}<Icon name="arrow-down" /></button>
    </div>

    <form v-if="!readonly" class="flex shrink-0 items-end gap-1.5 border-t border-line bg-surface p-2" @submit.prevent="send">
      <button v-if="attach" type="button" :disabled="disabled" aria-label="Attach a file" title="Attach a file" data-chat-attach
        class="grid size-9 shrink-0 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:opacity-50" @click="emit('attach')"><Icon name="paperclip" /></button>
      <textarea ref="box" v-model="draft" rows="1" :disabled="disabled" :placeholder="disabled ? 'This conversation is closed' : placeholder" :aria-label="placeholder" enterkeyhint="send"
        class="block max-h-[132px] min-h-9 min-w-0 flex-1 resize-none rounded-lg border border-line-strong bg-surface px-3 py-[7px] text-[13.5px] leading-5 text-ink placeholder:text-ink-4 focus:border-brand-500 focus:focus-ring disabled:bg-surface-2 disabled:text-ink-4"
        @keydown="onKey" @input="grow" />
      <button type="submit" :disabled="!canSend" aria-label="Send" title="Send (Enter)" data-chat-send
        :class="['grid size-9 shrink-0 place-items-center rounded-lg focus-visible:focus-ring', canSend ? 'bg-brand-500 text-on-brand hover:bg-brand-600' : 'bg-surface-3 text-ink-4']"><Icon name="send" /></button>
    </form>
  </section>
</template>
