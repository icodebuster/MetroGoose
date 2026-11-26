<script setup>
/**
 * The box a comment is written in: a text field that grows as you type, with @mentions. <CommentThread> uses it for new comments, replies and edits.
 * <CommentComposer v-model="text" :mentions="['Morgan Lee', 'Sam Rivera']" placeholder="Internal note for the team..." @submit="post" />
 * v-model: the text. The parent owns it: set it back to '' once the comment is stored.
 * mentions: names offered after typing @ (or pressing the @ button). The list filters as you type; Up / Down move, Enter or Tab picks, Esc closes it.
 * Cmd / Ctrl + Enter submits. Empty text cannot be submitted.
 * Emits `submit` { text, mentions }: text is trimmed, mentions are the offered names still written as @Name in it.
 * Emits `cancel` on Esc (once the list is closed) and from the cancel button.
 * busy: the comment is being saved, so the field and the button are locked. submit-label: the button text (default "Comment").
 * cancel-label: adds a cancel button with that text, for replies and edits. compact: one line to start, less padding, no shortcut hint.
 * autofocus: focus the field when it appears. Exposes focus(). aria-label goes to the field (default: the placeholder).
 */
import { computed, nextTick, onMounted, ref, useId, watch } from 'vue'
import Avatar from './Avatar.vue'
import Btn from './Btn.vue'
import { usePopover } from './usePopover'
import { mentionQuery, mentionsIn } from './mentions'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  placeholder: { type: String, default: 'Write a comment...' },
  mentions: { type: Array, default: () => [] },
  busy: Boolean,
  submitLabel: { type: String, default: 'Comment' },
  cancelLabel: String,
  autofocus: Boolean,
  compact: Boolean,
})
const emit = defineEmits(['submit', 'cancel'])
const model = defineModel({ type: String, default: '' })
const listId = 'mention-' + useId()
const field = ref(null)
const text = computed(() => model.value || '')
const canSubmit = computed(() => !!text.value.trim() && !props.busy)
const KEY = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || '') ? '⌘' : 'Ctrl'

// The field grows with its text up to MAX px, then scrolls.
const MAX = 220
function grow() {
  const el = field.value
  if (!el) return
  el.style.height = 'auto'
  if (!el.scrollHeight) { el.style.height = ''; return } // not laid out yet (inside a closed panel)
  el.style.height = Math.min(el.scrollHeight, MAX) + 'px'
  el.style.overflowY = el.scrollHeight > MAX ? 'auto' : 'hidden'
}
watch(text, () => nextTick(grow))

// Mention list: anchored to the whole field, open while the caret sits in an @word that matches someone.
const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 220, maxHeight: 264, fit: true })
const query = ref(null)
const hi = ref(0)
let dismissed = -1 // start of an @word whose list was closed with Esc: it stays closed until another @ is typed
const matches = computed(() => {
  if (!query.value) return []
  const q = query.value.text.toLowerCase()
  const first = [], rest = []
  for (const n of props.mentions) {
    const l = String(n).toLowerCase()
    if (l.startsWith(q)) first.push(n)
    else if (l.split(/\s+/).some((w) => w.startsWith(q))) rest.push(n)
  }
  return [...first, ...rest]
})
let closing = false // true while this component closes the list itself, as opposed to Esc or a click outside
function shut() { closing = true; hide(); closing = false }
function close() { query.value = null; shut() }
function track() {
  const el = field.value
  const q = el && props.mentions.length && !props.busy ? mentionQuery(el.value, el.selectionStart) : null
  if (!q) { dismissed = -1; return close() }
  if (q.start === dismissed) return
  query.value = q
  if (!matches.value.length) return shut() // nobody matches: hide, but keep tracking so backspace brings the list back
  hi.value = Math.min(hi.value, matches.value.length - 1)
  if (!open.value) { hi.value = 0; show() }
}
watch(open, (v) => { if (!v && !closing && query.value) { dismissed = query.value.start; query.value = null } }, { flush: 'sync' })
function scrollHi() { nextTick(() => panel.value?.querySelector('[data-hi="true"]')?.scrollIntoView({ block: 'nearest' })) }

/** Replace the text and put the caret at `caret`. The DOM is written first so the caret does not jump to the end. */
function setText(next, caret) {
  const el = field.value
  if (!el) return
  el.value = next
  model.value = next
  el.focus()
  el.setSelectionRange(caret, caret)
  grow()
}
function pick(name) {
  const el = field.value, q = query.value
  if (!el || !q) return
  const before = el.value.slice(0, q.start), after = el.value.slice(el.selectionStart).replace(/^ /, '')
  const insert = `@${name} `
  close()
  setText(before + insert + after, before.length + insert.length)
}
function startMention() {
  const el = field.value
  if (!el || props.busy) return
  const pos = el.selectionStart ?? el.value.length
  const before = el.value.slice(0, pos), after = el.value.slice(el.selectionEnd ?? pos)
  const insert = (before && !/[\s(]$/.test(before) ? ' ' : '') + '@'
  dismissed = -1
  setText(before + insert + after, before.length + insert.length)
  track()
}

function submit() {
  if (!canSubmit.value) return
  const t = text.value.trim()
  close()
  emit('submit', { text: t, mentions: mentionsIn(t, props.mentions) })
}
function onInput(e) { model.value = e.target.value; grow(); track() }
function onKey(e) {
  if (e.isComposing) return
  const n = matches.value.length
  if (open.value && n) {
    if (e.key === 'ArrowDown') { e.preventDefault(); hi.value = (hi.value + 1) % n; return scrollHi() }
    if (e.key === 'ArrowUp') { e.preventDefault(); hi.value = (hi.value - 1 + n) % n; return scrollHi() }
    if ((e.key === 'Enter' && !e.metaKey && !e.ctrlKey) || e.key === 'Tab') { e.preventDefault(); return pick(matches.value[hi.value]) }
  }
  if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); submit() }
  else if (e.key === 'Escape') emit('cancel') // with the list open, Esc is taken by the list and never arrives here
}
function onKeyUp(e) { if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) track() }

function focus() {
  const el = field.value
  if (!el) return
  el.focus({ preventScroll: true })
  el.setSelectionRange(el.value.length, el.value.length)
}
onMounted(() => { grow(); if (props.autofocus) focus() })
defineExpose({ focus })
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <div ref="trigger" :style="$attrs.style"
    :class="['@container w-full min-w-0 rounded-lg border bg-surface shadow-xs transition-colors focus-within:border-brand-500 focus-within:focus-ring', open ? 'border-brand-500' : 'border-line-strong', busy && '!bg-surface-2 !shadow-none', $attrs.class]">
    <textarea ref="field" v-bind="rest($attrs)" :value="text" :rows="compact ? 1 : 2" :placeholder="placeholder" :disabled="busy" :aria-label="$attrs['aria-label'] || placeholder"
      aria-autocomplete="list" :aria-controls="open ? listId : undefined" :aria-activedescendant="open && matches.length ? `${listId}-${hi}` : undefined"
      :class="['block w-full resize-none bg-transparent text-ink outline-none placeholder:text-ink-4 disabled:text-ink-3', compact ? 'px-2.5 pb-1 pt-2 text-[13.5px] leading-5' : 'px-3 pb-1 pt-2.5 text-sm leading-[21px]']"
      @input="onInput" @keydown="onKey" @keyup="onKeyUp" @click="track" />
    <div :class="['flex items-center gap-1.5', compact ? 'px-1.5 pb-1.5' : 'px-2 pb-2']">
      <button v-if="mentions.length" type="button" :disabled="busy" aria-label="Mention someone" title="Mention someone" @mousedown.prevent @click="startMention"
        class="grid size-7 shrink-0 place-items-center rounded-md text-[15px] font-semibold leading-none text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:pointer-events-none disabled:opacity-50">@</button>
      <span v-if="!compact" class="hidden min-w-0 truncate text-xs text-ink-4 first:pl-1 @sm:inline">{{ KEY }} + Enter to send</span>
      <span class="min-w-0 flex-1" />
      <Btn v-if="cancelLabel" size="sm" variant="ghost" :disabled="busy" @click="emit('cancel')">{{ cancelLabel }}</Btn>
      <Btn size="sm" variant="primary" :loading="busy" :disabled="!canSubmit" @click="submit">{{ submitLabel }}</Btn>
    </div>
    <Teleport to="body">
      <div v-if="open && matches.length" :id="listId" ref="panel" :style="style" role="listbox" aria-label="People to mention"
        class="z-[80] max-h-64 min-w-[220px] max-w-[calc(100vw/var(--z)-16px)] overflow-y-auto rounded-xl border border-line bg-surface p-1.5 shadow-lg">
        <button v-for="(n, i) in matches" :id="`${listId}-${i}`" :key="n" type="button" role="option" tabindex="-1" :aria-selected="i === hi" :data-hi="i === hi"
          :class="['flex w-full items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-left text-[13.5px]', i === hi ? 'bg-surface-3 font-semibold text-ink' : 'text-ink-2']"
          @mousedown.prevent @click="pick(n)" @mousemove="hi = i">
          <Avatar :name="String(n)" size="sm" /><span class="min-w-0 flex-1 truncate">{{ n }}</span>
        </button>
      </div>
    </Teleport>
  </div>
</template>
