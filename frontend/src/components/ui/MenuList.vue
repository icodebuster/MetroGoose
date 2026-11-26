<script setup>
/**
 * The menu panel: what a Dropdown opens, or a menu that is always on show.
 * items: [{ label, icon, to, href, click, danger, kbd, right, disabled, children }] | '-' (separator) | { heading }
 *   Items with `click` run it (and the menu emits `pick`); items with `to` navigate; `href` opens a new tab.
 *   kbd: the item's keyboard shortcut, written as useHotkeys writes it: 'r', 'mod+d', 'shift+enter'. It is printed at the end of the
 *     row the way the platform writes it (the Command sign on a Mac, Ctrl elsewhere) and, while the menu has focus, pressing it runs
 *     the item. To make the same key work with the menu closed, bind it on the page: useHotkeys(() => hotkeysFor(items)).
 *   right: plain text at the end of the row (a count, the current value). It is not a shortcut.
 *   children: a submenu, in the same format. It opens when the row is pointed at or pressed, or with the right arrow. Keep to one level.
 * autofocus: move focus into the menu when it appears, so the arrow keys and the shortcuts work at once (Dropdown sets it).
 *   true focuses the menu with no row lit; 'first' or 'last' lights that row. With it, Tab emits `close` and page shortcuts stay quiet.
 * label: the menu's name for screen readers.
 * Keys: the arrows, Home, End and a first letter move; Enter or Space runs the row; the right arrow opens a submenu, the left arrow or Esc leaves it.
 * Emits pick (item) and close. Exposes focus('first' | 'last'); with no argument the menu itself takes focus.
 */
import { computed, getCurrentInstance, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { comboAria, comboLabel, comboMatches } from './useHotkeys'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  items: { type: Array, required: true },
  autofocus: { type: [Boolean, String], default: false },
  label: String,
  // Set by the menu itself on the submenu it opens: `scope` is the whole menu's items, whose shortcuts also work inside the submenu.
  nested: Boolean,
  scope: Array,
})
const emit = defineEmits(['pick', 'close'])
const router = getCurrentInstance()?.proxy?.$router
const root = ref(null)
const subMenu = ref(null)

const isItem = (m) => !!m && typeof m === 'object' && !m.heading
const hasSub = (m) => !!m?.children?.length
// Only pass the attributes each element kind needs (an undefined `href` would wipe RouterLink's own href).
function attrsFor(m) {
  if (hasSub(m)) return { type: 'button' }
  if (m.to) return { to: m.to }
  if (m.href) return { href: m.href, target: '_blank', rel: 'noopener' }
  if (m.click) return { type: 'button' }
  return { href: '#' }
}
const tagFor = (m) => (hasSub(m) ? 'button' : m.to ? 'RouterLink' : m.href || !m.click ? 'a' : 'button')
// A menu that is always on show is one stop in the Tab order (its first row); the arrows move inside it.
const firstOn = computed(() => props.items.findIndex((m) => isItem(m) && !m.disabled))

/* ---- running a row ---- */
function run(m, i, e) {
  if (m.disabled) { e.preventDefault(); return }
  if (hasSub(m)) { e.preventDefault(); openSub(i, e.detail === 0); return }
  if (m.click) { e.preventDefault(); m.click(m) }
  else if (!m.to && !m.href) e.preventDefault()
  emit('pick', m)
}
/** The same from a shortcut key, where there is no element to click (the row may sit in a closed submenu). */
function activate(m) {
  if (m.click) m.click(m)
  else if (m.to) router?.push(m.to)
  else if (m.href) window.open(m.href, '_blank', 'noopener')
  emit('pick', m)
}
const leaves = (list) => list.flatMap((m) => (!isItem(m) ? [] : hasSub(m) ? leaves(m.children) : [m]))

/* ---- focus ---- */
const rowEls = () => [...(root.value?.querySelectorAll(':scope > [role="menuitem"]:not([aria-disabled="true"])') || [])]
function focusRow(n) {
  const els = rowEls()
  if (els.length) els[((n % els.length) + els.length) % els.length].focus({ preventScroll: true })
  else root.value?.focus({ preventScroll: true })
}
function focus(which) {
  if (which === 'first') focusRow(0)
  else if (which === 'last') focusRow(-1)
  else root.value?.focus({ preventScroll: true })
}
/** The outermost menu: a submenu counts as part of the menu that opened it. */
function top() {
  let el = root.value
  for (let p = el?.parentElement?.closest('[role="menu"]'); p; p = p.parentElement?.closest('[role="menu"]')) el = p
  return el
}
onMounted(() => { if (props.autofocus) focus(props.autofocus === true ? undefined : props.autofocus) })

/* ---- the submenu: drawn inside this menu's element (so a press on it is not "outside" for a popover) but placed on the viewport ---- */
const sub = ref(-1) // index of the row whose submenu is open
const subPos = ref({ left: '0px', top: '0px' })
let hoverTimer = 0
function placeSub() {
  const el = subMenu.value?.$el, row = root.value?.querySelector(`:scope > [data-i="${sub.value}"]`)
  if (!el?.getBoundingClientRect || !row) return
  // In CSS px of the (possibly zoomed) page, kept 8px inside the viewport; with no room on the right it opens on the left.
  const z = currentZoom(), vw = window.innerWidth / z, vh = window.innerHeight / z
  const box = root.value.getBoundingClientRect(), p = row.getBoundingClientRect(), r = el.getBoundingClientRect(), w = r.width / z, h = r.height / z
  let left = box.right / z - 4, top = p.top / z - 7
  if (left + w > vw - 8) left = box.left / z - w + 4 >= 8 ? box.left / z - w + 4 : Math.max(8, vw - w - 8)
  if (top + h > vh - 8) top = Math.max(8, vh - h - 8)
  subPos.value = { left: left + 'px', top: top + 'px' }
}
function openSub(i, focusFirst) {
  clearTimeout(hoverTimer)
  sub.value = i
  // Placed before the browser paints, so the submenu never shows in the wrong place.
  nextTick(() => { placeSub(); if (focusFirst) subMenu.value?.focus('first') })
}
function closeSub(refocus) {
  clearTimeout(hoverTimer)
  const i = sub.value
  if (i < 0) return
  sub.value = -1
  if (refocus) root.value?.querySelector(`:scope > [data-i="${i}"]`)?.focus({ preventScroll: true })
}
watch(() => props.items, () => { if (sub.value >= 0 && !hasSub(props.items[sub.value])) sub.value = -1 })
watch(sub, (i, was) => {
  if ((i >= 0) === (was >= 0)) return
  const f = i >= 0 ? 'addEventListener' : 'removeEventListener'
  window[f]('scroll', placeSub, true)
  window[f]('resize', placeSub)
})
function onHover(e, i, m) {
  if (e.pointerType === 'touch' || m.disabled) return
  // Where focus already is in the menu, it follows the pointer, so the arrow keys carry on from the row being pointed at.
  if (top()?.contains(document.activeElement) && document.activeElement !== e.currentTarget) e.currentTarget.focus({ preventScroll: true })
  if (hasSub(m)) { if (sub.value !== i) { clearTimeout(hoverTimer); hoverTimer = setTimeout(() => openSub(i, false), 120) } }
  else if (sub.value >= 0) { clearTimeout(hoverTimer); hoverTimer = setTimeout(() => closeSub(false), 180) }
}
const keepSub = () => clearTimeout(hoverTimer) // the pointer reached the submenu: do not close it on the way there

// A submenu takes Esc before a popover underneath can (that listens on document), so Esc steps back one level instead of closing everything.
function onWinKey(e) {
  if (e.key !== 'Escape' || !root.value?.contains(document.activeElement)) return
  e.preventDefault()
  e.stopPropagation()
  emit('close')
}
onMounted(() => { if (props.nested) window.addEventListener('keydown', onWinKey, true) })
onBeforeUnmount(() => {
  clearTimeout(hoverTimer)
  window.removeEventListener('keydown', onWinKey, true)
  window.removeEventListener('scroll', placeSub, true)
  window.removeEventListener('resize', placeSub)
})

/* ---- keys ---- */
function onKey(e) {
  const mine = e.target === root.value || e.target.parentElement === root.value // not a key pressed inside the submenu
  const plain = !e.ctrlKey && !e.metaKey && !e.altKey
  const els = rowEls(), i = els.indexOf(document.activeElement), cur = els[i]
  const done = () => { e.preventDefault(); e.stopPropagation() }
  if (mine && plain && !e.shiftKey && e.key.startsWith('Arrow')) {
    if (e.key === 'ArrowDown') { done(); focusRow(i + 1) }
    else if (e.key === 'ArrowUp') { done(); focusRow(i < 0 ? -1 : i - 1) }
    else if (e.key === 'ArrowRight') { if (cur?.dataset.sub) { done(); openSub(Number(cur.dataset.i), true) } }
    else if (props.nested) { done(); emit('close') }
  }
  else if (mine && plain && (e.key === 'Home' || e.key === 'PageUp')) { done(); focusRow(0) }
  else if (mine && plain && (e.key === 'End' || e.key === 'PageDown')) { done(); focusRow(-1) }
  else if (e.key === 'Tab') { if (props.autofocus || props.nested) { done(); emit('close') } }
  // Enter or Space on a lit row runs that row, whatever shortcut another row may have.
  else if (mine && cur && plain && !e.shiftKey && (e.key === 'Enter' || e.key === ' ')) { if (e.key === ' ') { done(); cur.click() } else e.stopPropagation() }
  else {
    const hit = leaves(props.scope || props.items).find((m) => m.kbd && !m.disabled && comboMatches(m.kbd, e))
    if (hit) { done(); activate(hit) }
    else if (mine && plain && e.key.length === 1 && e.key !== ' ') {
      const ch = e.key.toLowerCase()
      const next = [...els.slice(i + 1), ...els.slice(0, i + 1)].find((el) => el.dataset.label?.startsWith(ch))
      if (next) { done(); next.focus({ preventScroll: true }) }
    }
  }
  // A menu that has taken focus owns the keyboard: shortcuts of the page behind stay quiet until it closes.
  if (props.autofocus && !props.nested && e.key !== 'Escape') e.stopPropagation()
}
defineExpose({ focus })
</script>
<template>
  <div ref="root" role="menu" tabindex="-1" :aria-label="label" class="min-w-[220px] overflow-hidden rounded-xl border border-line bg-surface p-1.5 shadow-lg outline-none" @keydown="onKey">
    <template v-for="(m, i) in items" :key="i">
      <div v-if="m === '-'" role="separator" class="my-1.5 h-px bg-line" />
      <div v-else-if="m.heading" class="px-2.5 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-4">{{ m.heading }}</div>
      <component :is="tagFor(m)" v-else v-bind="attrsFor(m)" role="menuitem" :tabindex="!autofocus && !nested && i === firstOn ? 0 : -1" :data-i="i" :data-sub="hasSub(m) ? 1 : undefined" :data-label="String(m.label ?? '').toLowerCase()"
        :aria-disabled="m.disabled || undefined" :aria-haspopup="hasSub(m) ? 'menu' : undefined" :aria-expanded="hasSub(m) ? sub === i : undefined" :aria-keyshortcuts="m.kbd ? comboAria(m.kbd) : undefined"
        @click="run(m, i, $event)" @pointermove="onHover($event, i, m)"
        :class="['flex w-full items-center gap-2.5 rounded-[7px] px-2.5 py-2 text-left text-[13.5px] outline-none hover:bg-surface-3 focus-visible:bg-surface-3 [&_svg]:size-4', m.danger ? 'text-red-700 dark:text-red-300 [&_svg]:text-red-600 dark:[&_svg]:text-red-400' : 'text-ink-2 [&_svg]:text-ink-3', m.disabled && 'cursor-not-allowed opacity-50', sub === i && hasSub(m) && 'bg-surface-3']">
        <Icon v-if="m.icon" :name="m.icon" />{{ m.label }}
        <template v-if="m.right || m.kbd || hasSub(m)">
          <span class="flex-1" />
          <span v-if="m.right" class="text-xs text-ink-4">{{ m.right }}</span>
          <span v-if="m.kbd" aria-hidden="true" data-kbd :class="['pl-2 text-xs', m.danger ? 'text-red-700/75 dark:text-red-300/75' : 'text-ink-4']">{{ comboLabel(m.kbd) }}</span>
          <Icon v-if="hasSub(m)" name="chevron-right" class="-mr-1 !size-3.5" />
        </template>
      </component>
    </template>
    <MenuList v-if="sub >= 0 && items[sub]?.children?.length" ref="subMenu" nested :scope="scope || items" :items="items[sub].children" :label="items[sub].label" :style="subPos" class="fixed z-[81] !min-w-[180px]"
      @pick="(m) => emit('pick', m)" @close="closeSub(true)" @pointerenter="keepSub" />
  </div>
</template>
