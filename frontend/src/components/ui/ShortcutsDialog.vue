<script setup>
/**
 * Keyboard shortcuts dialog: every shortcut of the app in one list that can be searched, usually opened with "?".
 * <ShortcutsDialog v-model:open="open" hotkey="?" :shortcuts="[
 *   { group: 'General', label: 'Search', keys: ['mod', 'K'] }, { group: 'Go to', label: 'Pipeline', keys: ['G', 'then', 'P'] }]" />
 * shortcuts: [{ group, label, keys, sub? }]. keys is a list of key names, one chip each. 'mod' shows as the Command sign on a Mac and Ctrl elsewhere;
 *   'shift', 'alt', 'ctrl', 'enter', 'esc', 'tab', 'space', 'up', 'down', 'left', 'right', 'backspace' and 'delete' are also drawn the way the platform writes them.
 *   The words 'then', 'or' and 'and' are printed between the chips: a sequence (G then P) or an alternative. sub is a quiet second line.
 * The dialog only lists the keys. Bind them with useHotkeys (useHotkeys.js, beside this file).
 * hotkey: a key that opens the dialog, such as "?". Nothing is bound without it, and it is ignored while the user types in a field.
 * title (default "Keyboard shortcuts"), placeholder, empty-text. searchable: false hides the search box (short lists).
 * columns: 2 (default) or 1, at 640px and wider; a phone always gets one. Slot #footer: a note or a link under the list.
 * It is a modal dialog: focus stays inside and returns to the opener, the page behind does not scroll, Esc or a press outside closes it.
 */
defineOptions({ inheritAttrs: false })
import { computed, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import Kbd from './Kbd.vue'
import { keyLabel, keyName, useHotkeys } from './useHotkeys'
import { useDialogTrap } from './useDialogTrap'
const props = defineProps({
  shortcuts: { type: Array, default: () => [] },
  title: { type: String, default: 'Keyboard shortcuts' },
  hotkey: String,
  placeholder: { type: String, default: 'Search shortcuts...' },
  emptyText: { type: String, default: 'No shortcuts match' },
  searchable: { type: Boolean, default: true },
  columns: { type: Number, default: 2 },
})
const open = defineModel('open', { type: Boolean, default: false })
const uid = 'keys-' + useId()
const panel = ref(null), input = ref(null)
const q = ref('')

const WORDS = ['then', 'or', 'and']
const isWord = (k) => WORDS.includes(String(k).toLowerCase())
/** The keys in words, for screen readers and for the search: "Command K", "G then P". */
const spoken = (keys) => keys.map((k) => (isWord(k) ? k : keyName(k))).join(' ')
const words = computed(() => q.value.trim().toLowerCase().split(/\s+/).filter(Boolean))
/** Rows that match every word typed, under their group, in the order the groups first appear. */
const groups = computed(() => {
  const out = []
  for (const s of props.shortcuts || []) {
    const keys = [].concat(s.keys || [])
    const hay = `${s.label} ${s.sub || ''} ${s.group || ''} ${keys.join(' ')} ${keys.map(keyLabel).join(' ')} ${spoken(keys)}`.toLowerCase()
    if (!words.value.every((w) => hay.includes(w))) continue
    let g = out.find((o) => o.label === (s.group || ''))
    if (!g) out.push((g = { label: s.group || '', rows: [] }))
    g.rows.push({ label: s.label, sub: s.sub, keys })
  }
  return out
})
const count = computed(() => groups.value.reduce((n, g) => n + g.rows.length, 0))
const hotkeyKeys = computed(() => (props.hotkey ? (props.hotkey === '+' ? ['+'] : props.hotkey.trim().split(/\s+/).flatMap((c, i) => [...(i ? ['then'] : []), ...c.split('+')])) : []))

const { trapTab } = useDialogTrap(open, panel, { initial: () => input.value })
watch(open, (v) => { if (v) q.value = '' })
useHotkeys(() => (props.hotkey ? { [props.hotkey]: () => { open.value = true } } : {}))

// Key signs (Command, Shift, arrows) are small and uneven in the mono face Kbd uses, so the chips here use the text face at one size.
const CHIP = 'min-w-[24px] text-center !font-sans !text-[12.5px] leading-[18px]'
let downOnScrim = false
function onScrimDown(e) { downOnScrim = e.target === e.currentTarget }
function onScrimClick() { if (downOnScrim) open.value = false } // a press that began inside the dialog does not count
function onKey(e) {
  e.stopPropagation() // modal: the shortcuts it lists must not fire while it is open
  if (e.key === 'Escape') { e.preventDefault(); open.value = false }
  else if (e.key === 'Tab') trapTab(e)
}
</script>
<template>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none motion-reduce:duration-0" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-100 motion-reduce:transition-none motion-reduce:duration-0">
      <div v-if="open" class="fixed inset-0 z-[70] flex items-start justify-center bg-[rgba(16,24,40,.48)] px-6 pt-[72px] dark:bg-black/65 max-sm:px-3 max-sm:pt-10" @pointerdown="onScrimDown" @click.self="onScrimClick" @keydown="onKey">
        <div ref="panel" v-bind="$attrs" role="dialog" aria-modal="true" :aria-labelledby="`${uid}-t`" tabindex="-1"
          :class="['flex max-h-[min(640px,calc(var(--vh)-120px))] w-full flex-col overflow-hidden rounded-2xl bg-surface shadow-xl outline-none dark:ring-1 dark:ring-line', columns === 1 ? 'max-w-[440px]' : 'max-w-[720px]']">
          <header class="flex shrink-0 items-center gap-3 border-b border-line py-3 pl-5 pr-3 max-sm:pl-4 max-sm:pr-2">
            <span class="grid size-9 shrink-0 place-items-center rounded-[10px] bg-surface-3 text-ink-2"><Icon name="keyboard" /></span>
            <h2 :id="`${uid}-t`" class="min-w-0 flex-1 truncate text-[16px] font-semibold tracking-[-0.01em] text-ink">{{ title }}</h2>
            <Btn variant="ghost" icon="x" title="Close" @click="open = false" />
          </header>
          <div v-if="searchable" class="flex shrink-0 items-center gap-2.5 border-b border-line px-5 py-2.5 text-ink-4 max-sm:px-4 [&_svg]:size-4">
            <Icon name="search" />
            <input ref="input" v-model="q" type="text" role="searchbox" :aria-label="placeholder" :aria-controls="`${uid}-list`" :placeholder="placeholder" autocomplete="off" autocapitalize="off" spellcheck="false"
              class="min-w-0 flex-1 bg-transparent text-[14px] text-ink outline-none placeholder:text-ink-4" />
            <button v-if="q" type="button" class="rounded px-1.5 py-0.5 text-[12px] font-semibold text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring" @click="q = ''; input?.focus()">Clear</button>
          </div>
          <div :id="`${uid}-list`" class="relative min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 py-4 max-sm:px-4">
            <p v-if="!count" class="py-8 text-center text-[13.5px] text-ink-3">
              {{ emptyText }}<template v-if="q.trim()"> "<b class="font-semibold text-ink [overflow-wrap:anywhere]">{{ q.trim() }}</b>"</template>
            </p>
            <div v-else :class="['gap-x-10', columns !== 1 && 'sm:columns-2']">
              <section v-for="(g, gi) in groups" :key="g.label" class="break-inside-avoid pb-5" :aria-labelledby="g.label ? `${uid}-g${gi}` : undefined">
                <h3 v-if="g.label" :id="`${uid}-g${gi}`" class="eyebrow mb-1">{{ g.label }}</h3>
                <ul>
                  <li v-for="(s, si) in g.rows" :key="si" class="flex items-center gap-3 border-b border-line py-[7px] last:border-b-0">
                    <span class="min-w-0 flex-1 text-[13.5px] leading-5 text-ink-2 [overflow-wrap:anywhere]">{{ s.label }}<span v-if="s.sub" class="block text-[12px] leading-4 text-ink-4">{{ s.sub }}</span></span>
                    <span role="img" :aria-label="spoken(s.keys)" class="flex max-w-[60%] shrink-0 flex-wrap items-center justify-end gap-1">
                      <template v-for="(k, ki) in s.keys" :key="ki">
                        <span v-if="isWord(k)" class="px-0.5 text-[12px] text-ink-4">{{ k }}</span>
                        <Kbd v-else :class="CHIP">{{ keyLabel(k) }}</Kbd>
                      </template>
                    </span>
                  </li>
                </ul>
              </section>
            </div>
          </div>
          <footer class="flex shrink-0 flex-wrap items-center gap-x-3 gap-y-1 border-t border-line bg-surface-2 px-5 py-2.5 text-[12px] text-ink-3 max-sm:px-4">
            <slot name="footer">
              <span v-if="hotkeyKeys.length" class="inline-flex items-center gap-1.5">Press
                <template v-for="(k, ki) in hotkeyKeys" :key="ki"><span v-if="isWord(k)">{{ k }}</span><Kbd v-else :class="CHIP">{{ keyLabel(k) }}</Kbd></template>
                to open this list
              </span>
            </slot>
            <span class="flex-1" />
            <span class="num" aria-live="polite">{{ count }} {{ count === 1 ? 'shortcut' : 'shortcuts' }}</span>
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
