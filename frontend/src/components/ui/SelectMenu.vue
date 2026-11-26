<script setup>
defineOptions({ inheritAttrs: false })
/**
 * Compact select for a short fixed list: a button that opens a styled list, with no search box. It replaces the browser's own <select>.
 * <SelectMenu v-model="pageSize" :options="[10, 20, 50, 100]" aria-label="Rows per page" />
 * For a long list, or one the user should search, use SelectInput (searchable) or Combobox (searches a server).
 * options: strings, numbers or [{ value, label, disabled? }]. v-model is the option's value, with its type kept (a number stays a number).
 *   An option whose value is '' or null is the "nothing picked" row and prints in muted text; `placeholder` shows when no option matches.
 * variant: 'field' (default) is a small bordered control. 'bare' has no look of its own: the host passes the classes (a cell in a grid,
 *   the unit on the end of a field, the month in a calendar header).
 * caret: the icon on the right ('chevron-down' by default), or false for none. size="md" makes a field as tall as a text input.
 * Keys: Enter, Space or the arrows open the list; Up, Down, Home and End move; Enter or Space picks; Tab picks and moves on; Esc closes.
 *   Typing letters jumps to the option that starts with them, open or closed. Focus stays on the button throughout.
 * @change fires with the new value when the user picks a different one. @keydown fires for the keys of the closed control before it
 *   acts on them: call preventDefault to take a key yourself (a grid that moves down on Enter).
 * id, aria-label, aria-describedby, class and style go to the button.
 */
import { computed, nextTick, ref, useId } from 'vue'
import Icon from './Icon.vue'
import { usePopover } from './usePopover'
import { currentZoom } from '@/lib/display'

const props = defineProps({
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: 'Select' },
  variant: { type: String, default: 'field' },
  size: String,
  caret: { type: [String, Boolean], default: 'chevron-down' },
  align: { type: String, default: 'left' },
  disabled: Boolean,
  error: Boolean,
})
const model = defineModel()
const emit = defineEmits(['change', 'keydown', 'blur'])
const id = 'sel-' + useId()

const opts = computed(() => props.options.map((x) => (x && typeof x === 'object'
  ? { value: x.value, label: String(x.label ?? x.value ?? ''), disabled: !!x.disabled }
  : { value: x, label: String(x), disabled: false })))
const same = (a, b) => a === b || (a != null && b != null && String(a) === String(b)) || ((a ?? '') === '' && (b ?? '') === '')
const sel = computed(() => opts.value.findIndex((o) => same(o.value, model.value)))
const selected = computed(() => opts.value[sel.value])
const muted = computed(() => !selected.value || (selected.value.value ?? '') === '')

const { open, trigger, panel, style, show, hide } = usePopover({ align: props.align, fit: true, maxHeight: 264 })
const hi = ref(-1)
const minW = ref('0px')

// The next option that can be picked, from `from` in direction `step`; `from` itself when there is none.
function seek(from, step) {
  for (let i = from + step; i >= 0 && i < opts.value.length; i += step) if (!opts.value[i].disabled) return i
  return from
}
const firstOn = () => seek(-1, 1)
const lastOn = () => seek(opts.value.length, -1)
function reveal(centre) {
  nextTick(() => {
    const el = panel.value?.querySelector('[data-hi="true"]')
    if (!el) return
    if (centre) panel.value.scrollTop = el.offsetTop - (panel.value.clientHeight - el.offsetHeight) / 2
    else el.scrollIntoView({ block: 'nearest' })
  })
}
async function openMenu(at) {
  if (props.disabled || open.value || !opts.value.length) return
  trigger.value?.focus({ preventScroll: true }) // a click does not focus a button in every browser, and the keys are read from it
  const w = trigger.value?.getBoundingClientRect().width || 0
  minW.value = Math.round(w / currentZoom()) + 'px'
  hi.value = at === 'first' ? firstOn() : at === 'last' ? lastOn() : sel.value >= 0 && !opts.value[sel.value].disabled ? sel.value : firstOn()
  await show()
  reveal(true)
}
function pick(o) {
  if (!o || o.disabled) return
  hide()
  if (!same(o.value, model.value)) { model.value = o.value; emit('change', o.value) }
}

// Letters typed within a moment of each other build one word; the same letter again steps through the options that start with it.
let typed = '', typedAt = 0
function typeahead(ch) {
  const now = Date.now()
  typed = now - typedAt > 600 ? ch : typed + ch
  typedAt = now
  const all = [...typed].every((c) => c === typed[0])
  const word = (all ? typed[0] : typed).toLowerCase()
  const from = open.value ? hi.value : sel.value
  const n = opts.value.length
  for (let k = all ? 1 : 0; k <= n; k++) {
    const i = (((from < 0 ? 0 : from) + k) % n + n) % n
    const o = opts.value[i]
    if (!o.disabled && o.label.toLowerCase().startsWith(word)) {
      if (open.value) { hi.value = i; reveal() } else pick(o)
      return
    }
  }
}
const take = (e) => { e.preventDefault(); e.stopPropagation() }
function onKey(e) {
  const k = e.key
  const plain = !e.ctrlKey && !e.metaKey && !e.altKey
  if (!open.value) {
    emit('keydown', e)
    if (e.defaultPrevented || props.disabled) return
    if (k === 'ArrowDown' || k === 'ArrowUp' || k === 'Enter' || k === ' ') { take(e); openMenu() }
    else if (k === 'Home' && plain) { take(e); openMenu('first') }
    else if (k === 'End' && plain) { take(e); openMenu('last') }
    else if (k.length === 1 && plain) { take(e); typeahead(k) }
    return
  }
  if (k === 'ArrowDown') { take(e); hi.value = seek(hi.value, 1); reveal() }
  else if (k === 'ArrowUp') { take(e); if (e.altKey) pick(opts.value[hi.value]); else { hi.value = seek(hi.value, -1); reveal() } }
  else if (k === 'Home') { take(e); hi.value = firstOn(); reveal() }
  else if (k === 'End') { take(e); hi.value = lastOn(); reveal() }
  else if (k === 'PageDown') { take(e); for (let n = 0; n < 8; n++) hi.value = seek(hi.value, 1); reveal() }
  else if (k === 'PageUp') { take(e); for (let n = 0; n < 8; n++) hi.value = seek(hi.value, -1); reveal() }
  else if (k === 'Enter' || k === ' ') { take(e); if (hi.value >= 0) pick(opts.value[hi.value]); else hide() }
  else if (k === 'Tab') { if (hi.value >= 0) pick(opts.value[hi.value]); else hide() } // not prevented: focus moves on
  else if (k.length === 1 && plain) { take(e); typeahead(k) }
}
function onBlur(e) { if (open.value) hide(); emit('blur', e) }

const LOOK = {
  field: 'inline-flex max-w-full cursor-pointer items-center gap-1.5 rounded-lg border bg-surface pl-2.5 pr-2 text-left text-ink shadow-xs outline-none focus-visible:border-brand-500 focus-visible:focus-ring disabled:cursor-not-allowed disabled:bg-surface-2 disabled:text-ink-3 disabled:shadow-none',
  bare: 'inline-flex cursor-pointer items-center gap-1 text-left outline-none disabled:cursor-not-allowed',
}
const look = computed(() => (props.variant === 'bare' ? LOOK.bare : [LOOK.field, props.size === 'md' ? 'h-[38px] text-sm' : 'h-8 text-[13px]',
  open.value ? 'border-brand-500 focus-ring' : props.error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong']))
defineExpose({ focus: () => trigger.value?.focus(), open: () => openMenu(), close: hide })
</script>
<template>
  <button ref="trigger" type="button" role="combobox" aria-haspopup="listbox" :aria-expanded="open" :aria-controls="open ? id : undefined"
    :aria-activedescendant="open && hi >= 0 ? `${id}-${hi}` : undefined" :disabled="disabled" :data-open="open || undefined" data-select-menu
    :class="look" @click="open ? hide() : openMenu()" @keydown="onKey" @blur="onBlur" v-bind="$attrs" :aria-invalid="error || $attrs['aria-invalid'] || undefined">
    <span :class="['min-w-0 flex-1 truncate', muted && 'text-ink-4']" data-select-value>{{ selected ? selected.label : placeholder }}</span>
    <Icon v-if="caret" :name="caret === true ? 'chevron-down' : caret" class="!size-3.5 shrink-0 !text-ink-4" />
  </button>
  <Teleport to="body">
    <!-- mousedown.prevent: pressing in the list never takes focus from the button, so the keys keep working and the host sees no blur. -->
    <div v-if="open" :id="id" ref="panel" role="listbox" :aria-label="$attrs['aria-label']" :style="[style, { minWidth: minW }]" data-select-list
      class="z-[80] max-h-64 overflow-y-auto overscroll-contain rounded-xl border border-line bg-surface p-1 text-[13px] shadow-lg scrollbar-thin" @mousedown.prevent>
      <div v-for="(o, i) in opts" :id="`${id}-${i}`" :key="i" role="option" :aria-selected="i === sel" :aria-disabled="o.disabled || undefined" :data-hi="i === hi"
        :class="['flex cursor-pointer select-none items-center gap-3 whitespace-nowrap rounded-md px-2.5 py-1.5', o.disabled ? '!cursor-not-allowed text-ink-4' : i === sel ? 'font-semibold text-ink' : (o.value ?? '') === '' ? 'text-ink-3' : 'text-ink-2', i === hi && 'bg-surface-3']"
        @click="pick(o)" @pointermove="!o.disabled && hi !== i && (hi = i)">
        <span class="min-w-0 flex-1 truncate">{{ o.label }}</span>
        <span class="grid size-3.5 shrink-0 place-items-center text-brand-600 [&_svg]:size-3.5"><Icon v-if="i === sel" name="check" /></span>
      </div>
    </div>
  </Teleport>
</template>
