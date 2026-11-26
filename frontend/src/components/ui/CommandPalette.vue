<script setup>
/**
 * Command palette: a search box over a list of places to go and things to do, opened from a button or a shortcut.
 * <CommandPalette v-model:open="open" :items="items" :recent="recentIds" hotkey="k" placeholder="Search or jump to..." @select="(item) => remember(item.id)" />
 * items: [{ id, label, sub?, icon?, tone?, group?, kbd?, to?, click?, keywords? }]. Typing filters on label, sub and keywords (every word must match),
 * puts labels that start with the query first, and highlights the match. Items with a group sit under that heading.
 * recent: ids listed under "Recent" while the box is empty. max: most rows shown (default 50). kbd: a shortcut hint on the row, for display only.
 * Up / Down / Home / End move, Enter runs the row: it navigates when the item has `to`, calls its `click`, emits select(item), then closes. Esc or a click outside closes.
 * hotkey: a letter that opens and closes it with Cmd or Ctrl (hotkey="k" is Cmd/Ctrl+K). No key is bound without it; bind one palette per page.
 * Remote results: listen to @search (the query, on every change, so debounce it), set loading while you wait (a spinner row),
 * and pass :filter="false" so the results you put in items are shown as they are.
 * Slots: #item="{ item, active }" replaces a row's content, #empty="{ query }" the no-results message (empty-text is its default wording).
 * It is a modal dialog teleported to body: focus stays inside, returns to what opened it on close, and the page behind does not scroll.
 */
defineOptions({ inheritAttrs: false })
import { computed, getCurrentInstance, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import Kbd from './Kbd.vue'
import Spinner from './Spinner.vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({
  items: { type: Array, default: () => [] },
  placeholder: { type: String, default: 'Search or jump to...' },
  recent: { type: Array, default: () => [] },
  loading: Boolean,
  emptyText: { type: String, default: 'No results' },
  hotkey: String,
  max: { type: Number, default: 50 },
  filter: { type: Boolean, default: true },
  label: { type: String, default: 'Command palette' },
})
const open = defineModel('open', { type: Boolean, default: false })
const emit = defineEmits(['search', 'select'])
const router = getCurrentInstance()?.proxy?.$router
const uid = 'cmd-' + useId()
const panel = ref(null), input = ref(null), listEl = ref(null)
const q = ref('')
const hi = ref(0)

const words = computed(() => q.value.trim().toLowerCase().split(/\s+/).filter(Boolean))
const low = (s) => String(s ?? '').toLowerCase()
/** 0: the label starts with the query. 1: a word in the label does. 2: the label holds every word. 3: sub or keywords do. -1: no match. */
function rank(it) {
  const label = low(it.label), t = words.value
  if (label.startsWith(t.join(' '))) return 0
  if (t.every((w) => label.includes(w))) return label.split(/[^a-z0-9]+/).some((w) => w.startsWith(t[0])) ? 1 : 2
  const hay = `${label} ${low(it.sub)} ${low([].concat(it.keywords || []).join(' '))}`
  return t.every((w) => hay.includes(w)) ? 3 : -1
}
const results = computed(() => {
  const all = props.items || []
  if (!words.value.length) {
    const recent = props.recent.map((id) => all.find((it) => it.id === id)).filter(Boolean)
    return [...recent.map((it) => ({ it, group: 'Recent' })), ...all.filter((it) => !recent.includes(it)).map((it) => ({ it, group: it.group || '' }))].slice(0, props.max)
  }
  const hits = props.filter ? all.map((it, i) => ({ it, i, r: rank(it) })).filter((x) => x.r >= 0).sort((a, b) => a.r - b.r || a.i - b.i).map((x) => x.it) : all
  return hits.slice(0, props.max).map((it) => ({ it, group: it.group || '' }))
})
/** Rows under their group headings, in the order the groups first appear (so the best match's group leads). n is the row's place in the whole list. */
const sections = computed(() => {
  const out = []
  for (const x of results.value) {
    let s = out.find((o) => o.label === x.group)
    if (!s) out.push((s = { label: x.group, rows: [] }))
    s.rows.push(x.it)
  }
  let n = 0
  return out.map((s) => ({ label: s.label, rows: s.rows.map((it) => ({ it, n: n++ })) }))
})
const flat = computed(() => sections.value.flatMap((s) => s.rows))
/** Text cut into plain and matched pieces, so the match is highlighted without v-html. Each word is marked once: at the start of a word when it can be, else where it first appears. */
function parts(text) {
  const s = String(text ?? ''), t = s.toLowerCase(), spans = []
  for (const w of words.value) {
    let at = -1
    for (let i = t.indexOf(w); i >= 0; i = t.indexOf(w, i + 1)) {
      if (at < 0) at = i
      if (i === 0 || /[^a-z0-9]/.test(t[i - 1])) { at = i; break }
    }
    if (at >= 0) spans.push([at, at + w.length])
  }
  const out = []
  let pos = 0
  for (const [from, to] of spans.sort((x, y) => x[0] - y[0])) {
    if (from < pos) continue // overlaps a longer hit already marked
    if (from > pos) out.push({ t: s.slice(pos, from), hit: false })
    out.push({ t: s.slice(from, to), hit: true })
    pos = to
  }
  if (pos < s.length || !out.length) out.push({ t: s.slice(pos), hit: false })
  return out
}

watch(q, (v) => { hi.value = 0; emit('search', v) })
watch(() => flat.value.length, (len) => { if (hi.value >= len) hi.value = Math.max(0, len - 1) })
function move(to) {
  const len = flat.value.length
  if (!len) return
  hi.value = (to + len) % len
  nextTick(() => listEl.value?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' }))
}
function run(row) {
  const it = row?.it
  if (!it) return
  if (it.to && router) router.push(it.to)
  it.click?.(it)
  emit('select', it)
  open.value = false
}
// Pressing a row, a heading or the footer must not take focus out of the search box.
function keepFocus(e) { if (!e.target.closest('input, textarea, select, button, a[href], [tabindex]')) e.preventDefault() }
function onKey(e) {
  e.stopPropagation() // modal: shortcuts of the page behind (its own search, a list's keys) must not fire while this is open
  if (e.isComposing) return
  if (e.key === 'ArrowDown') { e.preventDefault(); move(hi.value + 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); move(hi.value - 1) }
  else if (e.key === 'Home') { e.preventDefault(); move(0) }
  else if (e.key === 'End') { e.preventDefault(); move(flat.value.length - 1) }
  else if (e.key === 'Enter') { e.preventDefault(); run(flat.value[hi.value]) }
  else if (e.key === 'Escape') { e.preventDefault(); open.value = false }
  else if (e.key === 'Tab') {
    // Focus trap: Tab cycles through what can take focus inside the panel (by default only the search box).
    const els = [...panel.value.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])')]
    const i = els.indexOf(document.activeElement)
    const next = els[(i + (e.shiftKey ? -1 : 1) + els.length) % els.length] || input.value
    e.preventDefault(); next.focus()
  }
}

// Open: remember what had focus, stop the page scrolling (keeping the width the scrollbar took), focus the box. Close: undo it all.
let opener = null, shell = null, restore = null
function lock() {
  const root = document.documentElement, was = { overflow: root.style.overflow, paddingRight: root.style.paddingRight }
  const before = root.clientWidth
  root.style.overflow = 'hidden'
  const gap = root.clientWidth - before
  if (gap > 0) root.style.paddingRight = `${gap}px`
  restore = () => { root.style.overflow = was.overflow; root.style.paddingRight = was.paddingRight; restore = null }
}
watch(open, (v) => {
  if (v) {
    opener = document.activeElement
    shell = panel.value?.parentElement || null // still in the DOM while the close transition runs, unlike the ref
    q.value = ''; hi.value = 0
    lock()
    nextTick(() => input.value?.focus({ preventScroll: true }))
  } else {
    restore?.()
    const back = opener, box = shell
    opener = shell = null
    // Give focus back unless something else has taken it since (a confirm dialog opened by the item, a new page).
    nextTick(() => { const a = document.activeElement; if (back?.isConnected && (!a || a === document.body || box?.contains(a))) back.focus?.({ preventScroll: true }) })
  }
}, { immediate: true, flush: 'post' })

// Cmd/Ctrl + hotkey toggles it. Caught first and stopped, so nothing else on the page reacts to the same keys.
// The listener only exists while hotkey is set.
function onHotkey(e) {
  if (!(e.metaKey || e.ctrlKey) || e.altKey || e.shiftKey || e.key?.toLowerCase() !== props.hotkey.toLowerCase()) return
  e.preventDefault(); e.stopPropagation()
  open.value = !open.value
}
watch(() => props.hotkey, (key, _, onCleanup) => {
  if (!key) return
  window.addEventListener('keydown', onHotkey, true)
  onCleanup(() => window.removeEventListener('keydown', onHotkey, true))
}, { immediate: true })
onBeforeUnmount(() => restore?.())
</script>
<template>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-100 motion-reduce:transition-none">
      <div v-if="open" class="fixed inset-0 z-[70] flex items-start justify-center bg-[rgba(16,24,40,.48)] px-6 pt-[72px] dark:bg-black/65 max-sm:px-3 max-sm:pt-10" @mousedown.self="open = false" @keydown="onKey">
        <div ref="panel" v-bind="$attrs" role="dialog" aria-modal="true" :aria-label="label" class="flex max-h-[min(560px,calc(var(--vh)-120px))] w-[640px] max-w-full flex-col overflow-hidden rounded-2xl bg-surface shadow-xl dark:ring-1 dark:ring-line" @mousedown="keepFocus">
          <div class="flex items-center gap-3 border-b border-line px-[18px] py-3.5 text-ink-4 max-sm:px-3.5 [&_svg]:size-5">
            <Icon name="search" />
            <input ref="input" v-model="q" type="text" role="combobox" aria-autocomplete="list" aria-expanded="true" :aria-controls="`${uid}-list`" :aria-activedescendant="flat.length ? `${uid}-${hi}` : undefined"
              :aria-label="label" :placeholder="placeholder" autocomplete="off" autocapitalize="off" spellcheck="false" class="min-w-0 flex-1 bg-transparent text-base text-ink outline-none placeholder:text-ink-4" />
            <Kbd class="max-sm:hidden">Esc</Kbd>
          </div>
          <div :id="`${uid}-list`" ref="listEl" role="listbox" :aria-label="label" class="min-h-0 flex-1 overflow-y-auto overscroll-contain p-2">
            <div v-if="loading" class="px-3 py-2.5" data-loading><Spinner size="sm" label="Searching..." /></div>
            <div v-else-if="!flat.length" class="px-4 py-8 text-center text-[13.5px] text-ink-3">
              <slot name="empty" :query="q.trim()">
                <div class="mx-auto mb-3 grid size-10 place-items-center rounded-xl border border-line bg-surface-3 text-ink-3 [&_svg]:size-5"><Icon name="search" /></div>
                {{ emptyText }}<template v-if="q.trim()"> for "<b class="font-semibold text-ink [overflow-wrap:anywhere]">{{ q.trim() }}</b>"</template>
              </slot>
            </div>
            <div v-for="(s, si) in sections" :key="s.label" role="group" :aria-labelledby="s.label ? `${uid}-g${si}` : undefined">
              <div v-if="s.label" :id="`${uid}-g${si}`" class="eyebrow px-3 pb-1 pt-3 !text-ink-4">{{ s.label }}</div>
              <div v-for="row in s.rows" :id="`${uid}-${row.n}`" :key="row.it.id ?? row.n" role="option" :aria-selected="row.n === hi" :data-id="row.it.id"
                :class="['flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2', row.n === hi ? 'bg-brand-50 shadow-[inset_0_0_0_1px_var(--color-brand-100)]' : '']" @mousemove="hi = row.n" @click="run(row)">
                <slot name="item" :item="row.it" :active="row.n === hi">
                  <div v-if="row.it.icon" :class="['grid size-8 shrink-0 place-items-center rounded-[9px] [&_svg]:size-[17px]', row.it.tone ? toneOf(row.it.tone).soft : 'bg-surface-3 text-ink-2']"><Icon :name="row.it.icon" /></div>
                  <div class="min-w-0 flex-1">
                    <div class="truncate text-[13.5px] font-semibold text-ink"><template v-for="(p, pi) in parts(row.it.label)" :key="pi"><mark v-if="p.hit" class="rounded-[3px] bg-amber-100 px-px text-inherit dark:bg-amber-500/30">{{ p.t }}</mark><template v-else>{{ p.t }}</template></template></div>
                    <div v-if="row.it.sub" class="truncate text-[12.5px] text-ink-3"><template v-for="(p, pi) in parts(row.it.sub)" :key="pi"><mark v-if="p.hit" class="rounded-[3px] bg-amber-100 px-px text-inherit dark:bg-amber-500/30">{{ p.t }}</mark><template v-else>{{ p.t }}</template></template></div>
                  </div>
                  <Kbd v-if="row.n === hi" class="shrink-0 max-sm:hidden">↵</Kbd>
                  <Kbd v-else-if="row.it.kbd" class="shrink-0 max-sm:hidden">{{ row.it.kbd }}</Kbd>
                </slot>
              </div>
            </div>
          </div>
          <div class="flex items-center gap-x-3 gap-y-1 border-t border-line bg-surface-2 px-4 py-2 text-[12px] text-ink-3 max-sm:px-3.5">
            <span class="inline-flex items-center gap-1.5"><Kbd>↑</Kbd><Kbd>↓</Kbd>move</span>
            <span class="inline-flex items-center gap-1.5"><Kbd>↵</Kbd>run</span>
            <span class="inline-flex items-center gap-1.5"><Kbd>Esc</Kbd>close</span>
            <span class="flex-1" />
            <span class="num" aria-live="polite">{{ flat.length }} {{ flat.length === 1 ? 'result' : 'results' }}</span>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
