<script setup>
/**
 * Split button: a main action joined to a chevron that opens a menu of alternatives.
 * <SplitButton variant="primary" icon="send" :items="[{ key: 'schedule', label: 'Schedule send', icon: 'clock' }, { key: 'draft', label: 'Save as draft' }]"
 *   @click="send" @select="(item) => run(item.key)">Send quote</SplitButton>
 * variant, size, icon, loading and disabled work as on Btn. The label is the default slot, or `label`.
 * items: [{ key, label, icon?, sub?, danger?, disabled?, click? }] | '-' (separator) | { heading }. sub is a second line under the label.
 * Clicking the main part emits `click`. Picking a menu item calls its `click` and emits `select` with the item.
 * remember (with v-model for the chosen key): the main part takes the label and icon of the chosen item and runs it, so the
 *   alternative picked last becomes the main action. Picking from the menu still runs that item straight away.
 *   In this mode `click` carries the item instead of the mouse event, and the item's own `click` is called too.
 * align: the edge the menu lines up with, right (default) | left. menu-title: the chevron's name (default "More options"). block: full width.
 * Keys: Enter or Space on the main part runs it. On the chevron Enter, Space or the down arrow opens the menu on its first item
 *   (the up arrow on its last). Inside: arrows, Home, End, a first letter, Enter. Esc closes and puts focus back on the chevron.
 */
import { computed, nextTick, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import { usePopover } from './usePopover'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  items: { type: Array, default: () => [] },
  label: String,
  variant: { type: String, default: 'secondary' },
  size: { type: String, default: 'md' },
  icon: String,
  loading: Boolean,
  disabled: Boolean,
  remember: Boolean,
  align: { type: String, default: 'right' },
  menuTitle: { type: String, default: 'More options' },
  block: Boolean,
})
const model = defineModel({ type: [String, Number] })
const emit = defineEmits(['click', 'select'])
const id = 'split-' + useId()
const { open, trigger, panel, style, show, hide } = usePopover({ align: props.align, fit: true })
const chev = ref(null)

const isItem = (m) => !!m && typeof m === 'object' && !m.heading
const real = computed(() => props.items.filter(isItem))
const hasMenu = computed(() => real.value.length > 0)
const off = computed(() => props.disabled || props.loading)
/** With remember: the item the main part stands for (the chosen key, else the first one that can be used). */
const current = computed(() => (props.remember ? real.value.find((m) => m.key === model.value) || real.value.find((m) => !m.disabled) || null : null))

const chevEl = () => chev.value?.$el || null
const itemEls = () => [...(panel.value?.querySelectorAll('[role^="menuitem"]:not([aria-disabled="true"])') || [])]
function focusItem(n) {
  const els = itemEls()
  if (els.length) els[((n % els.length) + els.length) % els.length].focus()
  else panel.value?.focus()
}
// The menu is never taller than the room on the roomier side of the control, so a long one scrolls instead of leaving the screen.
const room = ref(320)
function measureRoom() {
  const el = trigger.value
  if (!el) return
  const z = currentZoom(), r = el.getBoundingClientRect()
  room.value = Math.max(120, Math.max(window.innerHeight / z - r.bottom / z, r.top / z) - 14)
}
async function openMenu(focus) {
  if (off.value) return
  measureRoom()
  await show()
  await nextTick()
  if (focus === 'first') focusItem(0)
  else if (focus === 'last') focusItem(-1)
  else panel.value?.focus() // opened with the pointer: no item is lit, but the arrow keys work
}
// usePopover closes on Esc and on a press outside. When it closes with focus still in the menu, hand focus back to the chevron.
watch(open, (v) => { if (!v && panel.value?.contains(document.activeElement)) chevEl()?.focus() })

function onMain(e) {
  hide()
  const it = current.value
  if (!it) { emit('click', e); return }
  it.click?.(it)
  emit('click', it)
}
// A click with detail 0 came from the keyboard (Enter or Space on the chevron): start on the first item.
function onToggle(e) { if (open.value) hide(); else openMenu(e.detail === 0 ? 'first' : null) }
function onChevKey(e) {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
  e.preventDefault()
  openMenu(e.key === 'ArrowUp' ? 'last' : 'first')
}
function onMainKey(e) { if (e.altKey && e.key === 'ArrowDown' && hasMenu.value) { e.preventDefault(); openMenu('first') } }
function choose(m) {
  if (m.disabled) return
  hide()
  chevEl()?.focus()
  if (props.remember) model.value = m.key
  m.click?.(m)
  emit('select', m)
}
function onMenuKey(e) {
  if (e.key === 'Escape') return // usePopover closes it
  e.stopPropagation() // page shortcuts stay quiet while the menu has focus
  const els = itemEls(), i = els.indexOf(document.activeElement)
  if (e.key === 'ArrowDown') { e.preventDefault(); focusItem(i + 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); focusItem(i < 0 ? -1 : i - 1) }
  else if (e.key === 'Home' || e.key === 'PageUp') { e.preventDefault(); focusItem(0) }
  else if (e.key === 'End' || e.key === 'PageDown') { e.preventDefault(); focusItem(-1) }
  else if (e.key === 'Tab') { hide(); chevEl()?.focus() } // Tab then moves on from the chevron
  else if (e.key.length === 1 && e.key !== ' ' && !e.ctrlKey && !e.metaKey && !e.altKey) {
    const ch = e.key.toLowerCase()
    const hit = [...els.slice(i + 1), ...els.slice(0, i + 1)].find((el) => el.dataset.label?.startsWith(ch))
    if (hit) { e.preventDefault(); hit.focus() }
  }
}

const CHEV = { sm: '!w-[26px]', md: '!w-8', lg: '!w-9' }
// The seam between the two parts: outlined variants share one border, filled ones get a faint line.
const SEAM = {
  secondary: '-ml-px', danger: '-ml-px', soft: '-ml-px !border-l-brand-200',
  primary: '!border-l-on-brand/30', 'danger-solid': '!border-l-white/30', ghost: '!border-l-line',
}
</script>
<template>
  <div ref="trigger" :class="['relative min-w-0 max-w-full align-middle', block ? 'flex w-full' : 'inline-flex']">
    <Btn data-split-main :variant="variant" :size="size" :icon="current?.icon || icon" :loading="loading" :disabled="disabled"
      :class="['relative min-w-0 focus-visible:z-[1]', hasMenu && '!rounded-r-none', block && 'flex-1']" @click="onMain" @keydown="onMainKey">
      <span class="truncate"><slot :item="current">{{ current ? current.label : label }}</slot></span>
    </Btn>
    <Btn v-if="hasMenu" ref="chev" data-split-toggle :variant="variant" :size="size" icon="chevron-down" :title="menuTitle" :disabled="off"
      aria-haspopup="menu" :aria-expanded="open" :aria-controls="open ? id : undefined"
      :class="['relative shrink-0 !rounded-l-none focus-visible:z-[1]', CHEV[size] || CHEV.md, SEAM[variant] || SEAM.secondary]" @click="onToggle" @keydown="onChevKey" />
    <Teleport to="body">
      <div v-if="open" :id="id" ref="panel" role="menu" :aria-label="menuTitle" tabindex="-1" :style="[style, { maxHeight: room + 'px' }]" @keydown="onMenuKey"
        class="z-[80] min-w-[220px] max-w-[min(340px,calc(100vw/var(--z)-16px))] overflow-y-auto rounded-xl border border-line bg-surface p-1.5 shadow-lg outline-none scrollbar-thin">
        <template v-for="(m, i) in items" :key="i">
          <div v-if="m === '-'" role="separator" class="my-1.5 h-px bg-line" />
          <div v-else-if="m.heading" class="px-2.5 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-4">{{ m.heading }}</div>
          <button v-else type="button" :role="remember ? 'menuitemradio' : 'menuitem'" :aria-checked="remember ? m.key === current?.key : undefined" tabindex="-1"
            :aria-disabled="m.disabled || undefined" :data-key="m.key" :data-label="String(m.label ?? '').toLowerCase()"
            :class="['flex w-full gap-2.5 rounded-[7px] px-2.5 py-2 text-left text-[13.5px] outline-none hover:bg-surface-3 focus:bg-surface-3 [&_svg]:size-4', m.sub ? 'items-start' : 'items-center',
              m.danger ? 'text-red-700 dark:text-red-300 [&_svg]:text-red-600 dark:[&_svg]:text-red-400' : 'text-ink-2 [&_svg]:text-ink-3', m.disabled && 'cursor-not-allowed opacity-50']"
            @click="choose(m)" @pointermove="!m.disabled && $event.currentTarget.focus()">
            <Icon v-if="m.icon" :name="m.icon" :class="m.sub && 'mt-0.5'" />
            <span class="min-w-0 flex-1">
              <span class="block truncate">{{ m.label }}</span>
              <span v-if="m.sub" class="block text-[12px] leading-4 text-ink-3">{{ m.sub }}</span>
            </span>
            <Icon v-if="remember && m.key === current?.key" name="check" :class="['!text-brand-600', m.sub && 'mt-0.5']" />
          </button>
        </template>
      </div>
    </Teleport>
  </div>
</template>
