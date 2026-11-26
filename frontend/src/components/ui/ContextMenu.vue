<script setup>
/**
 * Context menu for any area: a right-click, a long press on touch, or Shift + F10 / the Menu key opens a menu at the pointer
 * (or at the focused element).
 * <ContextMenu :items="items" @select="(item, row) => run(item.key, row)">
 *   <template #default="{ open }"><li v-for="row in rows" :key="row.id" tabindex="0" @contextmenu="open($event, row)">...</li></template>
 * </ContextMenu>
 * items: [{ key?, label, icon?, kbd?, danger?, disabled?, click?, to?, children? }] | '-' (divider) | { heading } (group label),
 *   or a function (context) => items when the menu depends on what was clicked. children is one level of submenu.
 *   click is called with (item, context). `to` navigates. kbd is the item's keyboard shortcut, written as useHotkeys writes it ('r', 'mod+d'):
 *   it is printed on the right the way the platform writes it and, while the menu is open, pressing it runs the item. Bind it on the page
 *   as well (useHotkeys) if it should work with the menu closed. Text that is already a label ('F2') is printed as it is.
 * Without the scope the whole area shares one menu and context is undefined. open(event, context) says which record the menu is for:
 *   call it from @contextmenu on a row (long presses and Shift + F10 arrive as that same event), or from @click on a "more" button,
 *   which drops the menu under the button. The scope also gives `context` (what the open menu is for, else null) and `active`, to highlight the row.
 * Emits select(item, context), open(context) and close. Exposes openAt(x, y, context), with viewport coordinates as in event.clientX / clientY, and close().
 * disabled: the browser's own menu shows. It also shows while Ctrl or Cmd is held, and inside text fields (cut, copy, paste).
 * long-press: ms a finger must rest (default 500). On touch screens text in the area cannot be selected, so the press is not taken for a selection.
 * label names the menu for screen readers. as: the wrapper's tag (default div).
 * Keys: arrows, Home, End and a first letter move; Enter or Space runs; the right arrow opens a submenu, the left arrow or Esc leaves it; Esc closes.
 * It stays inside the viewport and closes on Esc, a press outside, scrolling, a window resize or Tab. Focus returns to where it was.
 */
import { computed, getCurrentInstance, nextTick, onBeforeUnmount, reactive, ref, shallowRef } from 'vue'
import Icon from './Icon.vue'
import { currentZoom } from '@/lib/display'
import { comboAria, comboLabel, comboMatches } from './useHotkeys'
const props = defineProps({
  items: { type: [Array, Function], required: true },
  disabled: Boolean,
  longPress: { type: Number, default: 500 },
  label: { type: String, default: 'Context menu' },
  as: { type: String, default: 'div' },
})
const emit = defineEmits(['select', 'open', 'close'])
const router = getCurrentInstance()?.proxy?.$router
const root = ref(null)

const st = reactive({ open: false, sub: -1 })
const ctx = shallowRef(null) // shallow: the context is handed back exactly as it was given (a row object stays that row object)
const pos = reactive([{ left: '0px', top: '0px' }, { left: '0px', top: '0px' }])
const panels = []
let at = { x: 0, y: 0, fx: 0, fy: 0 }, opener = null, openedAt = 0

const listFor = (context) => (typeof props.items === 'function' ? props.items(context) : props.items) || []
const rootItems = computed(() => (st.open ? listFor(ctx.value) : []))
/** The menu, and beside it the open submenu. Both are drawn by the same template. */
const levels = computed(() => {
  const out = [{ items: rootItems.value, label: props.label }]
  const parent = rootItems.value[st.sub]
  if (parent?.children?.length) out.push({ items: parent.children, label: parent.label })
  return out
})

/* ---- placing: fixed, in CSS px of the (possibly zoomed) page, kept 8px inside the viewport ---- */
function view() { const z = currentZoom(); return { z, vw: window.innerWidth / z, vh: window.innerHeight / z } }
function placeRoot() {
  const el = panels[0]
  if (!el) return
  const { z, vw, vh } = view(), r = el.getBoundingClientRect(), w = r.width / z, h = r.height / z
  let left = at.x / z, top = at.y / z
  // No room on the right or below: open on the other side of the pointer (or of the button it was opened from).
  if (left + w > vw - 8) left = at.fx / z - w >= 8 ? at.fx / z - w : Math.max(8, vw - w - 8)
  if (top + h > vh - 8) top = at.fy / z - h >= 8 ? at.fy / z - h : Math.max(8, vh - h - 8)
  pos[0] = { left: left + 'px', top: top + 'px' }
}
function placeSub() {
  const el = panels[1], parent = panels[0]?.querySelector(`[data-i="${st.sub}"]`)
  if (!el || !parent) return
  const { z, vw, vh } = view(), p = parent.getBoundingClientRect(), r = el.getBoundingClientRect(), w = r.width / z, h = r.height / z
  let left = p.right / z + 4, top = p.top / z - 7
  if (left + w > vw - 8) left = p.left / z - w - 4 >= 8 ? p.left / z - w - 4 : Math.max(8, vw - w - 8)
  if (top + h > vh - 8) top = Math.max(8, vh - h - 8)
  pos[1] = { left: left + 'px', top: top + 'px' }
}

/* ---- opening and closing ---- */
const itemEls = (lvl) => [...(panels[lvl]?.querySelectorAll('[role="menuitem"]:not([aria-disabled="true"])') || [])]
function focusItem(lvl, n) {
  const els = itemEls(lvl)
  if (els.length) els[((n % els.length) + els.length) % els.length].focus()
  else panels[lvl]?.focus()
}
function show(x, y, context, info = {}) {
  if (props.disabled || !listFor(context).length) return
  const was = st.open
  if (!was) opener = document.activeElement
  ctx.value = context
  st.sub = -1
  at = { x, y, fx: info.flipX ?? x, fy: info.flipY ?? y }
  openedAt = performance.now()
  const z = currentZoom()
  pos[0] = { left: x / z + 'px', top: y / z + 'px' }
  st.open = true
  if (!was) listen(true)
  if (info.touch) holdTouch()
  emit('open', context)
  // Measured and clamped before the browser paints, so the menu never shows in the wrong place.
  nextTick(() => { placeRoot(); if (info.keyboard) focusItem(0, 0); else panels[0]?.focus() })
}
function close(refocus = true) {
  if (!st.open) return
  clearTimeout(hoverTimer)
  const inside = panels.some((p) => p?.contains(document.activeElement))
  st.open = false
  st.sub = -1
  ctx.value = null
  listen(false)
  const back = opener
  opener = null
  if (refocus && back?.isConnected && back !== document.body && (inside || document.activeElement === document.body)) back.focus?.({ preventScroll: true })
  emit('close')
}
let hoverTimer = 0
const keepSub = () => clearTimeout(hoverTimer) // the pointer reached the submenu: do not close it on the way there
function openSub(i, focus) {
  clearTimeout(hoverTimer)
  st.sub = i
  nextTick(() => { placeSub(); if (focus) focusItem(1, 0) })
}
function closeSub(focus) {
  clearTimeout(hoverTimer)
  const i = st.sub
  if (i < 0) return
  st.sub = -1
  if (focus) panels[0]?.querySelector(`[data-i="${i}"]`)?.focus()
}

let pressed = null, pressTimer = 0
function onDocDown(e) {
  if (panels.some((p) => p?.contains(e.target))) return
  // Remembered just long enough for the click that completes this press: on a "more" button it must not reopen the menu.
  pressed = e.target
  clearTimeout(pressTimer)
  pressTimer = setTimeout(() => { pressed = null }, 700)
  close(false) // focus goes to whatever was pressed
}
function onScroll(e) {
  if (panels.some((p) => p && (p === e.target || p.contains(e.target)))) return // scrolling a long menu itself is fine
  if (performance.now() - openedAt < 150) return // the tail of a scroll that ended just before the menu opened
  close()
}
function onResize() { close() }
// On window, capture: Esc is ours before a popover or a dialog underneath can take it.
function onWinKey(e) {
  if (e.key !== 'Escape') return
  e.preventDefault()
  e.stopPropagation()
  if (st.sub >= 0 && panels[1]?.contains(document.activeElement)) closeSub(true)
  else close()
}
function listen(on) {
  const f = on ? 'addEventListener' : 'removeEventListener'
  document[f]('pointerdown', onDocDown, true)
  window[f]('scroll', onScroll, true)
  window[f]('resize', onResize)
  window[f]('keydown', onWinKey, true)
}
onBeforeUnmount(() => { listen(false); cancelLong(); release(); clearTimeout(pressTimer); clearTimeout(hoverTimer) })

/* ---- the three ways in all end as one `contextmenu` event, so a row's @contextmenu="open($event, row)" sees every one of them ---- */
const EDITABLE = 'input, textarea, select, [contenteditable=""], [contenteditable="true"]'
const seen = new WeakSet(), infoOf = new WeakMap()
let kbdAt = 0, touchAt = 0, lastPointer = 'mouse'
function fire(target, x, y, info) {
  const ev = new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: x, clientY: y, view: window })
  infoOf.set(ev, info)
  ;(target?.isConnected ? target : root.value)?.dispatchEvent(ev)
}
function fromEvent(e, context) {
  if (props.disabled || !e) return
  if (e.type !== 'contextmenu') { // a click or key press on a "more" button: drop the menu under it
    const el = e.currentTarget instanceof Element ? e.currentTarget : e.target
    if (!(el instanceof Element)) return
    if (e.detail !== 0 && pressed && el.contains(pressed)) { pressed = null; return } // the same press has just closed this menu
    e.preventDefault?.()
    const r = el.getBoundingClientRect()
    show(r.left, r.bottom + 4, context, { keyboard: e.detail === 0, flipX: r.right, flipY: r.top - 4 })
    return
  }
  if (seen.has(e)) return
  seen.add(e)
  cancelLong()
  if (e.isTrusted && (e.ctrlKey || e.metaKey)) return // the browser's own menu
  if (e.target.closest?.(EDITABLE)) return // text fields keep cut, copy and paste
  e.preventDefault()
  const now = performance.now()
  // The browser's own event that follows a key press or a long press we have already answered.
  if (e.isTrusted && (now - kbdAt < 600 || (st.open && now - touchAt < 900))) return
  const info = infoOf.get(e) || { touch: e.isTrusted && lastPointer !== 'mouse' }
  if (info.touch) touchAt = now
  show(e.clientX, e.clientY, context, info)
}
function onKeydown(e) {
  if (props.disabled || !(e.key === 'ContextMenu' || (e.shiftKey && e.key === 'F10')) || e.target.closest?.(EDITABLE)) return
  e.preventDefault()
  kbdAt = performance.now()
  const r = e.target.getBoundingClientRect()
  fire(e.target, r.left + Math.min(24, r.width / 2), r.top + Math.min(Math.max(r.height - 4, 0), 36), { keyboard: true })
}

/* ---- long press ---- */
let lp = null, finger = false, holding = false
const eatClick = (e) => { e.stopPropagation(); e.preventDefault() }
function cancelLong() { if (lp) clearTimeout(lp.timer); lp = null }
function release() {
  finger = false
  cancelLong()
  window.removeEventListener('pointerup', release, true)
  window.removeEventListener('pointercancel', release, true)
  // The finger that opened the menu has lifted: from now on taps count again.
  if (holding) setTimeout(() => { holding = false; document.removeEventListener('click', eatClick, true) }, 80)
}
/** Until the finger lifts, its release must not press the row underneath or the menu item that appeared under it. */
function holdTouch() {
  if (!finger || holding) return
  holding = true
  document.addEventListener('click', eatClick, true)
}
function onDown(e) {
  lastPointer = e.pointerType || 'mouse'
  if (props.disabled || lastPointer === 'mouse' || e.isPrimary === false || e.target.closest?.(EDITABLE)) return
  cancelLong()
  finger = true
  window.addEventListener('pointerup', release, true)
  window.addEventListener('pointercancel', release, true)
  const { clientX: x, clientY: y, target } = e
  lp = { x, y, timer: setTimeout(() => { lp = null; touchAt = performance.now(); fire(target, x, y, { touch: true }) }, props.longPress) }
}
function onMove(e) { if (lp && Math.hypot(e.clientX - lp.x, e.clientY - lp.y) > 10) cancelLong() } // the finger is scrolling, not pressing

/* ---- inside the menu ---- */
function run(m, context) {
  if (m.to && router) router.push(m.to)
  m.click?.(m, context)
  emit('select', m, context)
}
function choose(m, lvl, i, e) {
  if (m.disabled || holding) return
  if (m.children?.length) { if (lvl === 0) openSub(i, e?.detail === 0); return }
  const context = ctx.value
  close()
  // From the keyboard, wait for the key press to finish: an action that opens a dialog would otherwise receive the same Enter.
  if (e?.detail === 0) setTimeout(() => run(m, context)); else run(m, context)
}
function onHover(e, lvl, i, m) {
  if (e.pointerType === 'touch' || m.disabled) return
  if (document.activeElement !== e.currentTarget) e.currentTarget.focus()
  if (lvl !== 0) return
  if (m.children?.length) { if (st.sub !== i) { clearTimeout(hoverTimer); hoverTimer = setTimeout(() => openSub(i, false), 120) } }
  else if (st.sub >= 0) { clearTimeout(hoverTimer); hoverTimer = setTimeout(() => closeSub(false), 180) }
}
function onMenuKey(e, lvl) {
  e.stopPropagation() // page shortcuts stay quiet while the menu has focus
  const els = itemEls(lvl), i = els.indexOf(document.activeElement), cur = els[i]
  if (e.key === 'ArrowDown') { e.preventDefault(); focusItem(lvl, i + 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); focusItem(lvl, i < 0 ? -1 : i - 1) }
  else if (e.key === 'Home' || e.key === 'PageUp') { e.preventDefault(); focusItem(lvl, 0) }
  else if (e.key === 'End' || e.key === 'PageDown') { e.preventDefault(); focusItem(lvl, -1) }
  else if (e.key === 'ArrowRight') { if (lvl === 0 && cur?.dataset.sub) { e.preventDefault(); openSub(Number(cur.dataset.i), true) } }
  else if (e.key === 'ArrowLeft') { if (lvl === 1) { e.preventDefault(); closeSub(true) } }
  else if (e.key === 'Tab') { e.preventDefault(); close() }
  // Enter or Space on a lit item runs that item (the button's own click); any other key may be an item's shortcut.
  else if (cur && (e.key === 'Enter' || e.key === ' ') && !e.ctrlKey && !e.metaKey && !e.altKey && !e.shiftKey) return
  else if (shortcut(e)) return
  else if (e.key.length === 1 && e.key !== ' ' && !e.ctrlKey && !e.metaKey && !e.altKey) {
    const ch = e.key.toLowerCase()
    const hit = [...els.slice(i + 1), ...els.slice(0, i + 1)].find((el) => el.dataset.label?.startsWith(ch))
    if (hit) { e.preventDefault(); hit.focus() }
  }
}
/** An item whose `kbd` is the key just pressed, in the menu or in one of its submenus, runs as if it had been chosen. */
const leaves = (list) => list.flatMap((m) => (!m || typeof m !== 'object' || m.heading ? [] : m.children?.length ? leaves(m.children) : [m]))
function shortcut(e) {
  const hit = leaves(rootItems.value).find((m) => m.kbd && !m.disabled && comboMatches(m.kbd, e))
  if (!hit || holding) return false
  e.preventDefault()
  const context = ctx.value
  close()
  setTimeout(() => run(hit, context)) // after the key press has finished, as for Enter
  return true
}
defineExpose({ openAt: (x, y, context) => show(x, y, context), close: () => close() })
</script>
<template>
  <component :is="as" ref="root" :class="!disabled && '[-webkit-touch-callout:none] pointer-coarse:select-none'"
    @contextmenu="fromEvent($event, undefined)" @keydown="onKeydown" @pointerdown="onDown" @pointermove="onMove">
    <slot :open="fromEvent" :context="ctx" :active="st.open" />
    <Teleport to="body">
      <template v-if="st.open">
        <div v-for="(lv, l) in levels" :key="l" :ref="(el) => (panels[l] = el)" role="menu" :aria-label="lv.label" tabindex="-1" :data-context-menu="l" :style="pos[l]"
          class="fixed z-[80] max-h-[calc(var(--vh)-16px)] min-w-[200px] max-w-[min(320px,calc(100vw/var(--z)-16px))] overflow-y-auto rounded-xl border border-line bg-surface p-1.5 shadow-lg outline-none scrollbar-thin"
          @keydown="onMenuKey($event, l)" @contextmenu.prevent @pointerenter="l === 1 && keepSub()">
          <template v-for="(m, i) in lv.items" :key="i">
            <div v-if="m === '-'" role="separator" class="my-1.5 h-px bg-line" />
            <div v-else-if="m.heading" class="px-2.5 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-4">{{ m.heading }}</div>
            <button v-else type="button" role="menuitem" tabindex="-1" :data-i="i" :data-key="m.key" :data-sub="m.children?.length ? 1 : undefined" :data-label="String(m.label ?? '').toLowerCase()"
              :aria-disabled="m.disabled || undefined" :aria-haspopup="m.children?.length ? 'menu' : undefined" :aria-expanded="m.children?.length ? l === 0 && st.sub === i : undefined" :aria-keyshortcuts="m.kbd ? comboAria(m.kbd) : undefined"
              :class="['flex w-full items-center gap-2.5 rounded-[7px] px-2.5 py-2 text-left text-[13.5px] outline-none hover:bg-surface-3 focus:bg-surface-3 [&_svg]:size-4',
                m.danger ? 'text-red-700 dark:text-red-300 [&_svg]:text-red-600 dark:[&_svg]:text-red-400' : 'text-ink-2 [&_svg]:text-ink-3',
                m.disabled && 'cursor-not-allowed opacity-50', l === 0 && st.sub === i && m.children?.length && 'bg-surface-3']"
              @click="choose(m, l, i, $event)" @pointermove="onHover($event, l, i, m)">
              <Icon v-if="m.icon" :name="m.icon" />
              <span class="min-w-0 flex-1 truncate">{{ m.label }}</span>
              <span v-if="m.kbd" aria-hidden="true" data-kbd :class="['shrink-0 pl-3 text-xs', m.danger ? 'text-red-700/75 dark:text-red-300/75' : 'text-ink-4']">{{ comboLabel(m.kbd) }}</span>
              <Icon v-if="m.children?.length" name="chevron-right" class="-mr-1 !size-3.5" />
            </button>
          </template>
        </div>
      </template>
    </Teleport>
  </component>
</template>
