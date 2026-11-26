<script setup>
/**
 * Formatted text with a toolbar: bold, italic, lists, links and placeholder tokens. For email bodies, notes and templates.
 * <RichTextEditor v-model="body" placeholder="Write a note..." :tokens="['contact_first_name', 'quote_number']" />
 * v-model: an HTML string limited to a safe set of tags (p, br, b, i, u, s, h2, blockquote, ul, ol, li, a and token spans).
 *   Anything else is stripped on the way in and on the way out, so an untidy value is replaced by its clean form as soon as it loads.
 *   Show it elsewhere with <RichTextView :html="body" />.
 * tools: the toolbar buttons in order, with '|' for a divider. Default: bold, italic, underline, |, bullets, numbers, |, link, clear.
 *   Also available: strike, heading, quote, undo, redo. An empty list hides the toolbar.
 * tokens: names offered as Insert chips. A token is stored as <span data-token="name">%{name}</span> and is deleted as one piece.
 * max-length: counts the plain text, shows the count and marks the editor when it is over. min-height: CSS height of the writing area.
 * readonly (no toolbar, text can still be selected), disabled, error, label (accessible name).
 * Cmd / Ctrl + B, I, U and Z work as usual, and Cmd / Ctrl + K adds or edits a link. Clear formatting also removes a link.
 * Pasted and dropped content comes in as plain text. Emits focus and blur. Exposes focus() and insertToken(name).
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { prompt } from '@/lib/ui'
import { RICH_TEXT, htmlToText, openInNewTab, sanitizeHtml } from '@/lib/richtext'
const props = defineProps({
  placeholder: String,
  tools: { type: Array, default: () => ['bold', 'italic', 'underline', '|', 'bullets', 'numbers', '|', 'link', 'clear'] },
  tokens: { type: Array, default: () => [] },
  maxLength: Number,
  minHeight: { type: String, default: '120px' },
  readonly: Boolean,
  disabled: Boolean,
  error: Boolean,
  label: { type: String, default: 'Text' },
})
const model = defineModel({ type: String, default: '' })
const emit = defineEmits(['focus', 'blur'])
const el = ref(null)
const focused = ref(false)
const active = ref({})
const editable = computed(() => !props.readonly && !props.disabled)
let last = '' // the HTML this editor last emitted or loaded, so the parent echoing it back does not move the caret

const TOOL = {
  bold: { icon: 'bold', title: 'Bold', cmd: 'bold' },
  italic: { icon: 'italic', title: 'Italic', cmd: 'italic' },
  underline: { icon: 'underline', title: 'Underline', cmd: 'underline' },
  strike: { icon: 'strikethrough', title: 'Strikethrough', cmd: 'strikeThrough' },
  bullets: { icon: 'list', title: 'Bulleted list', cmd: 'insertUnorderedList' },
  numbers: { icon: 'list-ordered', title: 'Numbered list', cmd: 'insertOrderedList' },
  heading: { icon: 'heading', title: 'Heading' },
  quote: { icon: 'blockquote', title: 'Quote' },
  link: { icon: 'link', title: 'Link' },
  clear: { icon: 'clear-format', title: 'Clear formatting' },
  undo: { icon: 'undo', title: 'Undo', cmd: 'undo' },
  redo: { icon: 'redo', title: 'Redo', cmd: 'redo' },
}
const bar = computed(() => props.tools.filter((t) => t === '|' || TOOL[t]))
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])

/* ---- content in and out ---- */
const lockTokens = () => el.value?.querySelectorAll('[data-token]').forEach((n) => n.setAttribute('contenteditable', 'false'))
function read() {
  const html = sanitizeHtml(el.value.innerHTML)
  return htmlToText(html) || /data-token|<li/.test(html) ? html : '' // an editor holding only empty paragraphs is empty
}
function sync() {
  const html = read()
  last = html
  if (html !== model.value) model.value = html
  refresh()
}
/** Show a value from outside. If it was unsafe or untidy, the model is replaced by what the editor actually holds. */
function load(html) {
  el.value.innerHTML = sanitizeHtml(html)
  lockTokens(); openInNewTab(el.value)
  last = read()
  if (last !== (model.value || '')) model.value = last
}
watch(model, (v) => { if ((v || '') !== last && el.value) load(v || '') })
const text = computed(() => htmlToText(model.value))
const over = computed(() => props.maxLength != null && text.value.length > props.maxLength)

/* ---- selection state for the toolbar ---- */
const sel = () => document.getSelection()
const inside = () => { const s = sel(); return !!(s && s.rangeCount && el.value?.contains(s.anchorNode)) }
function up(tag) { let n = sel()?.anchorNode; while (n && n !== el.value) { if (n.nodeType === 1 && n.tagName === tag) return n; n = n.parentNode } return null }
function refresh() {
  if (!inside()) return
  const q = (c) => { try { return document.queryCommandState(c) } catch { return false } }
  active.value = { bold: q('bold'), italic: q('italic'), underline: q('underline'), strike: q('strikeThrough'), bullets: q('insertUnorderedList'), numbers: q('insertOrderedList'), heading: !!up('H2'), quote: !!up('BLOCKQUOTE'), link: !!up('A') }
}
function caretToEnd() { const r = document.createRange(); r.selectNodeContents(el.value); r.collapse(false); const s = sel(); s.removeAllRanges(); s.addRange(r) }
function focus() { el.value?.focus(); if (!inside()) caretToEnd() }

/* ---- commands ---- */
function exec(cmd, arg) { if (!inside()) focus(); document.execCommand(cmd, false, arg); sync() }
function run(name) {
  if (!editable.value) return
  if (name === 'link') return link()
  if (name === 'heading') return exec('formatBlock', up('H2') ? '<p>' : '<h2>')
  if (name === 'quote') return up('BLOCKQUOTE') ? exec('outdent') : exec('formatBlock', '<blockquote>')
  if (name === 'clear') { exec('removeFormat'); if (up('A')) exec('unlink'); if (up('H2') || up('BLOCKQUOTE')) exec('formatBlock', '<p>'); return }
  exec(TOOL[name].cmd)
}
async function link() {
  if (!inside()) focus()
  const s = sel()
  const existing = up('A')
  const range = s.rangeCount ? s.getRangeAt(0).cloneRange() : null
  const url = await prompt({ title: existing ? 'Edit link' : 'Add link', label: 'Web address', value: existing?.getAttribute('href') || 'https://', placeholder: 'https://', confirmLabel: existing ? 'Update link' : 'Add link' })
  // Wait for the key press that confirmed the dialog to finish. Refocusing inside it would send that Enter to the editor,
  // where it replaces the selected text.
  await new Promise((r) => setTimeout(r))
  el.value.focus()
  if (range) { if (existing) range.selectNodeContents(existing); s.removeAllRanges(); s.addRange(range) }
  if (!url || url === 'https://') return
  const href = /^(https?:|mailto:|tel:)/i.test(url) ? url : 'https://' + url
  if (s.isCollapsed) exec('insertHTML', `<a href="${esc(href)}">${esc(href)}</a>`)
  else exec('createLink', href)
}
function insertToken(name) {
  if (!editable.value) return
  if (!inside()) focus()
  exec('insertHTML', `<span data-token="${esc(name)}" contenteditable="false">%{${esc(name)}}</span>&nbsp;`)
  lockTokens()
}
defineExpose({ focus, insertToken })

/* ---- events ---- */
function onPaste(e) {
  e.preventDefault()
  const t = e.clipboardData?.getData('text/plain') || ''
  if (t) exec('insertText', t)
}
function onKey(e) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); e.stopPropagation(); run('link') }
}
function onFocus() {
  focused.value = true
  try { document.execCommand('defaultParagraphSeparator', false, 'p') } catch { /* older engines keep their default */ }
  refresh(); emit('focus')
}
function onBlur() { focused.value = false; emit('blur') }
onMounted(() => { load(model.value || ''); document.addEventListener('selectionchange', refresh) })
onBeforeUnmount(() => document.removeEventListener('selectionchange', refresh))
</script>
<template>
  <div :class="['min-w-0 rounded-lg border bg-surface shadow-xs transition-shadow', focused ? 'border-brand-500 focus-ring' : error || over ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', disabled && 'bg-surface-2 opacity-70 shadow-none']">
    <div v-if="bar.length && !readonly" role="toolbar" :aria-label="`${label} formatting`" class="flex flex-wrap items-center gap-0.5 rounded-t-lg border-b border-line bg-surface-2 px-2 py-1.5">
      <template v-for="(t, i) in bar" :key="i">
        <span v-if="t === '|'" class="mx-1 h-[18px] w-px bg-line" />
        <button v-else type="button" :title="t === 'link' && active.link ? 'Edit link' : TOOL[t].title" :aria-label="TOOL[t].title" :aria-pressed="t in active ? !!active[t] : undefined" :disabled="!editable" @mousedown.prevent @click="run(t)"
          class="grid size-[30px] place-items-center rounded-md text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:pointer-events-none disabled:opacity-50 aria-pressed:bg-brand-50 aria-pressed:text-brand-700 [&_svg]:size-4">
          <Icon :name="TOOL[t].icon" />
        </button>
      </template>
    </div>
    <div v-if="tokens.length && !readonly" class="flex flex-wrap items-center gap-1.5 border-b border-line bg-surface-2 px-2.5 py-2 text-xs text-ink-3">
      <span>Insert</span>
      <button v-for="t in tokens" :key="t" type="button" :title="`Insert %{${t}}`" :disabled="!editable" @mousedown.prevent @click="insertToken(t)"
        class="inline-flex h-[22px] items-center gap-0.5 whitespace-nowrap rounded-[5px] border border-dashed border-brand-200 bg-surface px-1.5 font-mono text-xs font-medium text-brand-700 hover:bg-brand-50 focus-visible:focus-ring disabled:pointer-events-none disabled:opacity-50 [&_svg]:size-[11px]">
        <Icon name="plus" />{{ t }}
      </button>
    </div>
    <div class="relative">
      <div ref="el" role="textbox" aria-multiline="true" :aria-label="label" :aria-readonly="readonly || undefined" :aria-disabled="disabled || undefined" :aria-invalid="error || over || undefined"
        :contenteditable="editable ? 'true' : 'false'" spellcheck="true" :style="{ minHeight }" :class="['max-h-[420px] overflow-y-auto px-3.5 py-3 outline-none', RICH_TEXT, disabled && 'cursor-not-allowed']"
        @input="sync" @focus="onFocus" @blur="onBlur" @paste="onPaste" @drop.prevent @keydown="onKey" />
      <div v-if="placeholder && !model" aria-hidden="true" class="pointer-events-none absolute left-3.5 top-3 text-[13.5px] leading-[21px] text-ink-4">{{ placeholder }}</div>
    </div>
    <div v-if="maxLength != null" class="flex items-center gap-2 border-t border-line px-3 py-1.5 text-[11.5px]">
      <span v-if="over" role="alert" class="font-medium text-red-700 dark:text-red-300">{{ text.length - maxLength }} over the limit</span>
      <span class="flex-1" />
      <span :class="['num', over ? 'font-semibold text-red-700 dark:text-red-300' : 'text-ink-4']">{{ text.length }} / {{ maxLength }}</span>
    </div>
  </div>
</template>
