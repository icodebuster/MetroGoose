/**
 * Keyboard shortcuts for a page or a component, and the helpers ShortcutsDialog uses to print key names.
 *   const { pending } = useHotkeys({
 *     'mod+s': save,                                    // mod is Cmd on a Mac and Ctrl elsewhere
 *     'g p': () => router.push('/pipeline'),            // a sequence: g, then p within a second
 *     '?': () => (help.value = true),                   // a symbol matches however the keyboard produces it (Shift + /)
 *     'mod+enter': { handler: send, input: true },      // input: true also fires while the user is typing in a field
 *   })
 * Combination: modifiers and one key joined by "+". Modifiers: mod, ctrl, meta (cmd), alt (option), shift.
 * Keys: a character, or enter, esc, space, tab, up, down, left, right, backspace, delete, home, end, pageup, pagedown, f1 to f12, plus.
 * Sequence: combinations separated by a space. A binding that is complete wins over a longer one that starts the same way.
 * A binding is a function, or { handler, input, repeat, preventDefault }:
 *   input: also fire in inputs, textareas, selects and editable text (ignored there by default).
 *   repeat: also fire while the key is held down. preventDefault: false leaves the browser's own action alone.
 * map may be a plain object, a ref or a function returning one, so bindings can change.
 * options: { enabled (boolean, ref or function), timeout (ms between the keys of a sequence, default 1000),
 *   target (an element or a ref to one, default window), capture, preventDefault (default true) }.
 * Returns { pending, stop }: pending is a ref holding the part of a sequence typed so far ('g'), '' otherwise.
 * Listeners are removed when the component unmounts (or call stop()).
 *
 * One shortcut, written once. A menu item or a button carries its shortcut as `kbd`, in the same notation ('r', 'mod+d', 'g p'):
 *   comboLabel('mod+shift+d')   how it prints: the Command and Shift signs and D on a Mac, 'Ctrl+Shift+D' elsewhere
 *   comboKeys('mod+shift+d')    ['mod', 'shift', 'd'], one entry per key chip (ShortcutsDialog takes this as `keys`)
 *   comboName, comboAria        the same in words for screen readers, and as an aria-keyshortcuts value
 *   comboMatches(combo, event)  true when a keydown event is that combination
 *   hotkeysFor(items)           a useHotkeys map from a list of menu items, so the menu, its buttons and the page keys share one list:
 *                               useHotkeys(() => hotkeysFor(actions.value))
 */
import { getCurrentScope, isRef, onScopeDispose, ref, unref, watch } from 'vue'

export const IS_MAC = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || '')

const ALIAS = { esc: 'escape', return: 'enter', space: ' ', spacebar: ' ', up: 'arrowup', down: 'arrowdown', left: 'arrowleft', right: 'arrowright', del: 'delete', plus: '+', cmd: 'meta', command: 'meta', win: 'meta', option: 'alt', opt: 'alt', control: 'ctrl' }
const norm = (k) => { const t = String(k).trim().toLowerCase(); return ALIAS[t] ?? t }
const MODIFIER_KEYS = ['Shift', 'Control', 'Alt', 'Meta', 'AltGraph', 'CapsLock']

/** 'mod+shift+k' -> { ctrl, meta, alt, shift, key, loose }. loose: a symbol, whose Shift state depends on the keyboard layout. */
const splitCombo = (combo) => (combo === '+' ? ['+'] : combo.replace(/\+\+$/, '+plus').split('+'))
function parseCombo(combo) {
  const parts = splitCombo(combo)
  const step = { ctrl: false, meta: false, alt: false, shift: false, key: '', loose: false }
  for (const p of parts) {
    const t = norm(p)
    if (t === 'mod') step[IS_MAC ? 'meta' : 'ctrl'] = true
    else if (t === 'ctrl' || t === 'meta' || t === 'alt' || t === 'shift') step[t] = true
    else step.key = t
  }
  step.loose = !step.shift && step.key.length === 1 && !/[a-z]/.test(step.key)
  return step
}
const parse = (binding) => String(binding).trim().split(/\s+/).map(parseCombo)

function matches(step, e) {
  if (!step || e.ctrlKey !== step.ctrl || e.metaKey !== step.meta || e.altKey !== step.alt) return false
  if (!step.loose && e.shiftKey !== step.shift) return false
  if (String(e.key).toLowerCase() === step.key) return true
  // Alt changes the character on a Mac (Alt + K types a ring), so fall back to the physical key.
  if (step.alt && /^[a-z]$/.test(step.key)) return e.code === 'Key' + step.key.toUpperCase()
  if (step.alt && /^\d$/.test(step.key)) return e.code === 'Digit' + step.key
  return false
}

const NOT_TEXT = /^(button|checkbox|radio|range|submit|reset|color|file|image)$/
/** True when key presses on `el` type text: inputs, textareas, selects and editable content. */
export function isTyping(el) {
  if (!el || !el.tagName) return false
  if (el.isContentEditable) return true
  return el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || (el.tagName === 'INPUT' && !NOT_TEXT.test(el.type))
}

export function useHotkeys(map, options = {}) {
  const { enabled = true, timeout = 1000, target, capture = false, preventDefault = true } = options
  const pending = ref('')
  const cache = new Map()
  let live = null // bindings (their text) still possible after the keys typed so far
  let depth = 0
  let timer = 0

  function bindings() {
    const m = typeof map === 'function' ? map() : unref(map)
    return Object.entries(m || {}).filter(([, v]) => v).map(([text, v]) => {
      if (!cache.has(text)) cache.set(text, parse(text))
      return { text, steps: cache.get(text), ...(typeof v === 'function' ? { handler: v } : v) }
    })
  }
  function reset() { live = null; depth = 0; pending.value = ''; clearTimeout(timer) }

  function onKey(e) {
    if (e.isComposing || MODIFIER_KEYS.includes(e.key)) return
    if (!(typeof enabled === 'function' ? enabled() : unref(enabled))) { reset(); return }
    const typing = isTyping(e.composedPath?.()[0] || e.target)
    const usable = (b) => (!typing || b.input) && (!e.repeat || b.repeat)
    const all = bindings()
    let d = live ? depth : 0
    let hits = (live ? all.filter((b) => live.includes(b.text)) : all).filter((b) => usable(b) && matches(b.steps[d], e))
    // Not the next key of the sequence in progress: it may still start another binding.
    if (!hits.length && live) { d = 0; hits = all.filter((b) => usable(b) && matches(b.steps[0], e)) }
    reset()
    if (!hits.length) return
    const done = hits.find((b) => b.steps.length === d + 1)
    if (done) {
      if (done.preventDefault ?? preventDefault) e.preventDefault()
      done.handler?.(e)
      return
    }
    live = hits.map((b) => b.text)
    depth = d + 1
    pending.value = hits[0].text.trim().split(/\s+/).slice(0, depth).join(' ')
    timer = setTimeout(reset, timeout)
  }

  let bound = null
  function unbind() { bound?.removeEventListener('keydown', onKey, capture); bound = null; reset() }
  function bind() {
    unbind()
    if (typeof window === 'undefined') return
    bound = unref(target) || window
    bound.addEventListener('keydown', onKey, capture)
  }
  const unwatch = isRef(target) ? watch(target, bind, { immediate: true, flush: 'post' }) : (bind(), null)
  const stop = () => { unwatch?.(); unbind() }
  if (getCurrentScope()) onScopeDispose(stop)
  return { pending, stop }
}

/* ---- key names for display ---- */
// [what a Mac shows, what other platforms show, how it is read out]
const KEYS = {
  mod: ['⌘', 'Ctrl', IS_MAC ? 'Command' : 'Control'], meta: ['⌘', 'Win', IS_MAC ? 'Command' : 'Windows'], ctrl: ['⌃', 'Ctrl', 'Control'],
  alt: ['⌥', 'Alt', IS_MAC ? 'Option' : 'Alt'], shift: ['⇧', 'Shift', 'Shift'], enter: ['↵', 'Enter', 'Enter'], escape: ['Esc', 'Esc', 'Escape'],
  tab: ['Tab', 'Tab', 'Tab'], ' ': ['Space', 'Space', 'Space'], backspace: ['⌫', 'Backspace', 'Backspace'], delete: ['Del', 'Del', 'Delete'],
  arrowup: ['↑', '↑', 'Up arrow'], arrowdown: ['↓', '↓', 'Down arrow'], arrowleft: ['←', '←', 'Left arrow'], arrowright: ['→', '→', 'Right arrow'],
  home: ['Home', 'Home', 'Home'], end: ['End', 'End', 'End'], pageup: ['Page up', 'Page up', 'Page up'], pagedown: ['Page down', 'Page down', 'Page down'],
  '?': ['?', '?', 'Question mark'], '/': ['/', '/', 'Slash'], '.': ['.', '.', 'Full stop'], ',': [',', ',', 'Comma'], '+': ['+', '+', 'Plus'], '-': ['-', '-', 'Minus'],
}
const plain = (k) => { const s = String(k); return s.length === 1 ? s.toUpperCase() : s.charAt(0).toUpperCase() + s.slice(1) }
/** What to print on a key chip: keyLabel('mod') is the Command sign on a Mac and 'Ctrl' elsewhere, keyLabel('k') is 'K'. */
export const keyLabel = (k) => { const t = KEYS[norm(k)]; return t ? t[IS_MAC ? 0 : 1] : plain(k) }
/** The same key in words, for screen readers: keyName('mod') is 'Command' or 'Control'. */
export const keyName = (k) => KEYS[norm(k)]?.[2] ?? plain(k)

/* ---- one shortcut written once: printed on a menu item or a button, and bound ---- */
const parsed = new Map()
const stepsOf = (combo) => { const k = String(combo ?? '').trim(); if (!parsed.has(k)) parsed.set(k, k ? parse(k) : []); return parsed.get(k) }
const combosOf = (combo) => String(combo ?? '').trim().split(/\s+/).filter(Boolean)
/** The keys of a shortcut, one entry per chip: comboKeys('mod+shift+d') is ['mod', 'shift', 'd'], comboKeys('g p') is ['g', 'then', 'p']. */
export const comboKeys = (combo) => combosOf(combo).flatMap((c, i) => [...(i ? ['then'] : []), ...splitCombo(c)])
/**
 * How a shortcut prints on a menu item or a button: on a Mac the signs run together ('mod+shift+d' is the Command sign, the Shift sign
 * and D), elsewhere the names are joined with a plus (Ctrl+Shift+D). A sequence reads 'G then P'. Text that is already a label passes through.
 */
export function comboLabel(combo) {
  return combosOf(combo).map((c) => {
    const labels = splitCombo(c).map(keyLabel)
    if (!IS_MAC) return labels.join('+')
    const last = labels.pop()
    return labels.join('') + (labels.length && last.length > 1 ? '\u2009' : '') + last // a thin space before a named key: Command Del
  }).join(' then ')
}
/** The shortcut in words, for screen readers: 'Command Shift D', 'G then P'. */
export const comboName = (combo) => comboKeys(combo).map((k) => (k === 'then' ? k : keyName(k))).join(' ')
/** The shortcut as an aria-keyshortcuts value ('Meta+Shift+D'). Sequences cannot be written there, so they give undefined. */
export function comboAria(combo) {
  const steps = stepsOf(combo)
  if (steps.length !== 1 || !steps[0].key) return undefined
  const s = steps[0], key = s.key === ' ' ? 'Space' : s.key.length === 1 ? s.key.toUpperCase() : s.key.charAt(0).toUpperCase() + s.key.slice(1)
  return [s.ctrl && 'Control', s.meta && 'Meta', s.alt && 'Alt', s.shift && 'Shift', key].filter(Boolean).join('+')
}
/** True when the keydown event `e` is the combination (a single one: sequences need useHotkeys). */
export function comboMatches(combo, e) { const steps = stepsOf(combo); return steps.length === 1 && matches(steps[0], e) }
/** True when the shortcut holds Ctrl, Cmd or Alt, so it cannot be mistaken for typing and may fire inside a text field. */
export const comboHasModifier = (combo) => stepsOf(combo).some((s) => s.ctrl || s.meta || s.alt)
/**
 * A useHotkeys map from a list of menu items: every item with a `kbd` that is not disabled gets a binding, submenu items (children) included.
 * run(item, event) is what a key press does; without it the item's own click is called. Shortcuts with Ctrl, Cmd or Alt also work
 * while the user types in a field; pass options ({ input, repeat, preventDefault }) to change that.
 *   useHotkeys(() => hotkeysFor(actionsFor(selected.value)), { target: list })
 */
export function hotkeysFor(items, run, options) {
  const map = {}
  const walk = (list) => {
    for (const m of list || []) {
      if (!m || typeof m !== 'object') continue
      if (m.children?.length) walk(m.children)
      else if (m.kbd && !m.disabled) map[m.kbd] = { input: comboHasModifier(m.kbd), ...options, handler: (e) => (run ? run(m, e) : m.click?.(m)) }
    }
  }
  walk(typeof items === 'function' ? items() : unref(items))
  return map
}
