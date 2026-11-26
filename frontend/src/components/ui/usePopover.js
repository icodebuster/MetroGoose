import { ref, onBeforeUnmount, nextTick } from 'vue'

/** Swallow the click that follows a pointerdown on `target` (the one that just closed a popover), and only that click. */
export function shieldNextClick(target) {
  const h = (e) => { cleanup(); if (target && (e.target === target || target.contains(e.target))) { e.stopPropagation(); e.preventDefault() } }
  const cleanup = () => document.removeEventListener('click', h, true)
  document.addEventListener('click', h, true)
  setTimeout(cleanup, 500)
}
import { currentZoom } from '@/lib/display'

/** Open popovers, innermost last: Esc closes only the top one (a select open inside a popover closes alone). */
const stack = []

/**
 * Anchored popover state for dropdowns. The panel is teleported to <body> and positioned
 * with `position: fixed` from the trigger's rect, so tables and scroll areas never clip it.
 */
export function usePopover({ minWidth = 220, maxHeight = 320, noZoom = false, align = 'left', fit = false } = {}) {
  const open = ref(false)
  const trigger = ref(null)
  const panel = ref(null)
  const style = ref({})

  function place() {
    const el = trigger.value?.$el || trigger.value // ref may be a component (Btn) or an element
    if (!el?.getBoundingClientRect) return
    // Work in CSS px of the (possibly zoomed) page: rects and the viewport are divided by the UI zoom.
    // noZoom: the panel is shown at 100% (for controls in the un-zoomed prototype strip).
    const z = currentZoom()
    const b = el.getBoundingClientRect()
    const k = noZoom ? 1 : z
    const r = { left: b.left / k, right: b.right / k, top: b.top / k, bottom: b.bottom / k, width: b.width / k }
    const vw = window.innerWidth / k, vh = window.innerHeight / k
    const width = Math.max(r.width, minWidth)
    // Once the panel is rendered, clamp with its real size (a date picker is wider than its field, a
    // long menu taller than the estimate) so it never runs off the right or bottom edge of the viewport.
    const pb = panel.value?.getBoundingClientRect?.()
    const realW = pb?.width ? pb.width / k : width
    const realH = pb?.height ? pb.height / k : maxHeight
    const below = vh - r.bottom
    const up = below < realH + 16 && r.top > below
    const W = Math.max(width, realW)
    // Left-aligned with the trigger; if that runs off the right edge, right-align with the trigger instead.
    // align: 'right' starts from the trigger's right edge (menus opened from a trailing "more" button).
    const left = align === 'right'
      ? (r.right - W >= 8 ? Math.min(r.right - W, vw - W - 8) : Math.max(8, Math.min(r.left, vw - W - 8)))
      : r.left + W <= vw - 8 ? r.left : Math.max(8, Math.min(r.right - W, vw - W - 8))
    // fit: the panel sizes to its content (a menu) instead of taking the trigger's width.
    const size = fit ? {} : { width: width + 'px' }
    style.value = up
      ? { position: 'fixed', left: left + 'px', bottom: vh - r.top + 6 + 'px', ...size }
      : { position: 'fixed', left: left + 'px', top: r.bottom + 6 + 'px', ...size }
    if (noZoom && z !== 1) style.value.zoom = 1 / z
  }
  // Clicking outside closes the popover. If that click would navigate (a link or a clickable table row)
  // it is swallowed, so closing a panel never opens a record by accident. Clicks on buttons and form
  // controls pass through, so "Clear", "Export", another chip or another field work in one click.
  const FOCUSABLE = 'button, input, textarea, select, [contenteditable=""], [contenteditable="true"]'
  function onDoc(e) {
    const el = trigger.value?.$el || trigger.value
    if (el?.contains?.(e.target) || panel.value?.contains(e.target)) return
    // A popover opened from inside this one (a select in a panel) is teleported outside it: a click there is not outside.
    if (stack.slice(stack.indexOf(me) + 1).some((p) => p.panel.value?.contains(e.target))) return
    hide()
    if (!e.target?.closest?.(FOCUSABLE)) shieldNextClick(e.target)
  }
  const me = { panel }
  let ro = null // watches the open panel's size
  function onKey(e) { if (e.key === 'Escape' && stack[stack.length - 1] === me) { e.stopPropagation(); hide() } }
  function show() {
    if (open.value) return
    place()
    open.value = true
    stack.push(me)
    nextTick(() => {
      place() // re-clamp with the rendered panel's real size
      // A panel whose content changes size while open (results that load, rows that are added) is re-clamped too.
      if (typeof ResizeObserver !== 'undefined' && panel.value?.nodeType === 1) { ro = new ResizeObserver(() => place()); ro.observe(panel.value) }
    })
    document.addEventListener('pointerdown', onDoc, true)
    document.addEventListener('keydown', onKey, true)
    window.addEventListener('scroll', place, true)
    window.addEventListener('resize', place)
    return nextTick()
  }
  function hide() {
    open.value = false
    ro?.disconnect(); ro = null
    const i = stack.indexOf(me); if (i >= 0) stack.splice(i, 1)
    document.removeEventListener('pointerdown', onDoc, true)
    document.removeEventListener('keydown', onKey, true)
    window.removeEventListener('scroll', place, true)
    window.removeEventListener('resize', place)
  }
  onBeforeUnmount(hide)
  return { open, trigger, panel, style, show, hide, toggle: () => (open.value ? hide() : show()) }
}
