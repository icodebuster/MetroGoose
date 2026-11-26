import { nextTick, onBeforeUnmount, watch } from 'vue'

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/**
 * What a modal layer needs besides its looks (shared by BottomSheet and ShortcutsDialog):
 * while `open` is true the page behind does not scroll (the width its scrollbar took is kept), focus moves into `panel`,
 * and on close focus goes back to whatever opened it, unless something else has taken it since.
 *   const { trapTab } = useDialogTrap(open, panel, { initial: () => input.value })
 * open, panel: refs. initial: returns the element to focus on open (default: an [autofocus] element inside, else the panel itself,
 *   which therefore needs tabindex="-1").
 * trapTab(event): call it for Tab key presses inside the layer; it wraps focus at either end of the panel.
 */
export function useDialogTrap(open, panel, { initial } = {}) {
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
      if (!restore) lock()
      nextTick(() => { const el = panel.value; if (el) (initial?.(el) || el.querySelector('[autofocus]') || el).focus({ preventScroll: true }) })
    } else {
      restore?.()
      const back = opener, box = shell
      opener = shell = null
      nextTick(() => { const a = document.activeElement; if (back?.isConnected && (!a || a === document.body || box?.contains(a))) back.focus?.({ preventScroll: true }) })
    }
  }, { immediate: true, flush: 'post' })
  onBeforeUnmount(() => restore?.())

  function trapTab(e) {
    const el = panel.value
    if (!el) return
    const list = [...el.querySelectorAll(FOCUSABLE)].filter((x) => x.getClientRects().length)
    const a = document.activeElement
    if (!list.length) { e.preventDefault(); el.focus({ preventScroll: true }); return }
    const outside = a === el || !el.contains(a)
    if (e.shiftKey && (outside || a === list[0])) { e.preventDefault(); list[list.length - 1].focus() }
    else if (!e.shiftKey && (outside || a === list[list.length - 1])) { e.preventDefault(); list[0].focus() }
  }
  return { trapTab }
}
