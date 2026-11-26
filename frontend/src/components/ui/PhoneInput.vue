<script setup>
/**
 * Phone number field, Australia first. v-model is an E.164 string ("+61412345678"), or '' when empty.
 * <PhoneInput v-model="contact.mobile" v-model:valid="mobileOk" aria-label="Mobile" />
 * The number is typed the way it is written at home and grouped as you go:
 *   0412 345 678, (03) 9555 0142, 13 11 14, 1300 123 456. A trunk 0 that was left off is put back.
 * The picker at the front chooses the country, each with its own grouping: Australia, New Zealand,
 *   United Kingdom, United States and Canada, Singapore, China, France, Germany, Hong Kong, India, Japan
 *   and the UAE, plus "Other country", where the whole number is typed with its + code.
 * countries: the ISO codes to offer, in order (default: all).
 * default-country (AU): the country of an empty field.
 * Typing or pasting a number that starts with + picks its country; a pasted 0011 or 00 prefix does too.
 * A stored national number ("0412 345 678") is read in the default country
 *   and becomes E.164 at the first edit.
 * v-model:valid is null while the field is empty, true for a number that fits its country's rules, and false
 *   otherwise. The field shows it: a green tick when valid; red once a full-length number is wrong,
 *   or when the user leaves it short.
 * readonly renders the number as a tel: link (national at home, with the country code elsewhere),
 *   or a dash when empty.
 * Picker keys: Enter, Space or the arrows open it; arrows, Home, End or a letter move;
 *   Enter picks; Esc closes.
 * aria-label, id and aria-describedby go to the input; class and style to the field. Exposes focus().
 * To print or check a number elsewhere:
 *   import { formatPhone, isValidPhone, parsePhone } from '@/components/ui/phoneText'.
 */
import { computed, nextTick, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { PHONE_COUNTRIES, PHONE_OTHER, capNational, formatInternational, formatNational, parsePhone, phoneComplete, phoneCountry, phoneValid, readInternational, toE164, toNational } from './phoneText'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  defaultCountry: { type: String, default: 'AU' }, countries: Array,
  placeholder: String, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: String, default: '' })
const valid = defineModel('valid', { type: Boolean, default: null })
const uid = useId()
const input = ref(null)

/* ---- state: the chosen country and the national digits as typed (for "Other country", every digit after the +) ---- */
const first = parsePhone(model.value, { country: props.defaultCountry })
const iso = ref(first.iso)
const national = ref(first.national)
const plus = ref(false) // "Other country" with nothing typed yet but the +
const country = computed(() => phoneCountry(iso.value))
const shown = computed(() => formatNational(country.value, national.value) || (plus.value && iso.value === 'ZZ' ? '+' : ''))
const e164 = computed(() => toE164(country.value, national.value))
watch(model, (v) => {
  if ((v || '') === e164.value) return
  const p = parsePhone(v, { country: props.defaultCountry })
  iso.value = p.iso; national.value = p.national; plus.value = false
})
const list = computed(() => {
  const picked = props.countries?.length ? props.countries.map((c) => PHONE_COUNTRIES.find((x) => x.iso === String(c).toUpperCase())).filter(Boolean) : PHONE_COUNTRIES
  const out = [...picked, PHONE_OTHER]
  if (!out.some((c) => c.iso === iso.value)) out.unshift(country.value) // a stored number from a country that is not offered still shows
  return out
})
const hint = computed(() => props.placeholder ?? (iso.value === 'ZZ' ? '+ country code and number' : formatNational(country.value, country.value.eg)))

/* ---- validity ---- */
const state = computed(() => phoneValid(country.value, national.value))
watch(state, (v) => { if (v !== valid.value) valid.value = v }, { immediate: true })
const touched = ref(false) // left with something typed: a short number is then called out
const showBad = computed(() => state.value === false && (touched.value || phoneComplete(country.value, national.value)))
const stateText = computed(() => (state.value ? 'Valid number' : !showBad.value ? '' : iso.value === 'ZZ' ? 'Not a valid international number' : `Not a valid ${country.value.name} number`))

/* ---- editing ---- */
const digitsOf = (s) => s.replace(/\D/g, '')
/** Index in `text` just after its first `n` digits (back), or just before digit n + 1 (forward, stepping over spaces and brackets). */
function caretAt(text, n, back) {
  let seen = 0
  for (let i = 0; i < text.length; i++) {
    if (!/\d/.test(text[i])) continue
    if (seen === n && !back) return i
    if (++seen === n && back) return i + 1
  }
  return n <= 0 && back ? Math.max(0, text.search(/\d/)) : text.length
}
function apply(next, el, pos, back) {
  const c = phoneCountry(next.iso)
  plus.value = next.iso === 'ZZ' && !next.national && !!next.plus
  const text = formatNational(c, next.national) || (plus.value ? '+' : '')
  if (el) { // write the field now, not on the next render, so the caret can be placed in the same turn
    el.value = text
    const at = pos >= next.national.length ? text.length : caretAt(text, pos, back)
    if (document.activeElement === el) el.setSelectionRange(at, at)
  }
  iso.value = next.iso
  national.value = next.national
  const out = toE164(c, next.national)
  if (out !== (model.value || '')) model.value = out
}
function onInput(e) {
  const el = e.target, now = el.value
  const caret = el.selectionStart ?? now.length
  const kind = e.inputType || ''
  const back = kind.startsWith('delete') && !kind.includes('Forward')
  const hasPlus = /^\s*\+/.test(now)
  let d = digitsOf(now), before = digitsOf(now.slice(0, caret)).length
  // A character that was turned away (a letter, a digit too many) leaves the caret where it was, not past the next space.
  let left = back || (!kind.startsWith('delete') && d === digitsOf(shown.value))
  // Only a space, bracket or dash was deleted: take the digit beside it too, or backspace would stall there.
  if (kind.startsWith('delete') && d === digitsOf(shown.value) && hasPlus === shown.value.startsWith('+') && now.length < shown.value.length) {
    if (!back) d = d.slice(0, before) + d.slice(before + 1)
    else if (before > 0) { d = d.slice(0, before - 1) + d.slice(before); before-- }
  }
  touched.value = false
  if (hasPlus || iso.value === 'ZZ') { // international: the country follows the code as soon as it is recognised
    if (!hasPlus && !d) return apply({ iso: props.defaultCountry, national: '' }, el, 0, back) // "Other country" emptied, + and all: back home
    const r = readInternational(d)
    return apply({ iso: r.iso, national: r.national, plus: true }, el, Math.max(0, before + r.shift), left)
  }
  const c = country.value
  let full = toNational(c, d) // may gain a trunk 0 or lose a habit digit in front: the caret moves with it
  const over = full.length - capNational(c, full).length
  if (over > 0 && before < d.length) { // a full number takes no more digits: drop what was just put in, not the end of the number
    const cut = Math.min(over, before)
    d = d.slice(0, before - cut) + d.slice(before)
    before -= cut
    full = toNational(c, d)
    left = true
  }
  apply({ iso: iso.value, national: capNational(c, full) }, el, Math.max(0, before + full.length - d.length), left)
}
/** A pasted number replaces the field when it carries its country (+, 0011, 00) or when the whole field is being replaced. */
function onPaste(e) {
  const t = e.clipboardData?.getData('text') ?? ''
  const el = e.target
  const whole = el.selectionStart === 0 && el.selectionEnd === el.value.length
  if (!/\d/.test(t) || !(whole || /^\s*(\+|0011|00)/.test(t))) return
  e.preventDefault()
  touched.value = false
  const p = parsePhone(t, { country: iso.value === 'ZZ' ? props.defaultCountry : iso.value })
  apply({ iso: p.iso, national: p.national }, el, Infinity, false)
}
function onBlur() {
  touched.value = !!national.value
  if (iso.value === 'ZZ' && !national.value) { plus.value = false; iso.value = phoneCountry(props.defaultCountry).iso } // nothing typed: back home
}

/* ---- country picker: a select-only combobox, focus stays on the button ---- */
const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 300 })
const hi = ref(0)
const scrollHi = () => nextTick(() => panel.value?.querySelector('[data-hi="true"]')?.scrollIntoView({ block: 'nearest' }))
function openMenu() {
  if (props.disabled || open.value) return
  hi.value = Math.max(0, list.value.findIndex((c) => c.iso === iso.value))
  show()
  scrollHi()
}
function pick(c, byKey) {
  hide()
  if (c.iso !== iso.value) {
    const from = country.value
    const digits = from.iso === 'ZZ' ? national.value : from.trunk && national.value.startsWith(from.trunk) ? national.value.slice(from.trunk.length) : national.value
    // The digits stay and are read in the new country. From "Other", a number that already starts with the new code loses it.
    const body = from.iso === 'ZZ' && c.dial && digits.startsWith(c.dial) ? digits.slice(c.dial.length) : digits
    const next = c.iso === 'ZZ' ? (digits ? from.dial + digits : '').slice(0, PHONE_OTHER.max) : capNational(c, toNational(c, body))
    touched.value = false
    apply({ iso: c.iso, national: next }, null)
  }
  // The key that picked must not land in the field, so move there on the next turn.
  if (byKey) setTimeout(() => input.value?.focus()); else input.value?.focus()
}
function move(to) { hi.value = Math.max(0, Math.min(list.value.length - 1, to)); scrollHi() }
function onPickerKey(e) {
  if (e.metaKey || e.ctrlKey || e.altKey) return
  if (!open.value) {
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) { e.preventDefault(); openMenu() }
    return
  }
  if (e.key === 'ArrowDown') { e.preventDefault(); move(hi.value + 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); move(hi.value - 1) }
  else if (e.key === 'Home') { e.preventDefault(); move(0) }
  else if (e.key === 'End') { e.preventDefault(); move(list.value.length - 1) }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); const c = list.value[hi.value]; if (c) pick(c, true) }
  else if (e.key === 'Tab') hide()
  else if (/^[a-z]$/i.test(e.key)) { // jump to the next country that starts with the letter
    const k = e.key.toLowerCase(), n = list.value.length
    for (let s = 1; s <= n; s++) { const i = (hi.value + s) % n; if (list.value[i].name.toLowerCase().startsWith(k)) { move(i); break } }
  }
}
const countryLabel = computed(() => (iso.value === 'ZZ' ? 'Country: other, typed with its + code' : `Country: ${country.value.name}, +${country.value.dial}`))

/* ---- read only ---- */
const readText = computed(() => (national.value ? (iso.value === phoneCountry(props.defaultCountry).iso ? formatNational(country.value, national.value) : formatInternational(country.value, national.value)) : ''))
defineExpose({ focus: () => input.value?.focus() })
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <template v-if="readonly">
    <a v-if="readText" :id="$attrs.id" :href="`tel:${e164}`" :aria-label="$attrs['aria-label'] ? `${$attrs['aria-label']}: ${readText}` : undefined"
      :class="['num whitespace-nowrap rounded text-sm font-medium text-brand-600 hover:underline focus-visible:focus-ring', $attrs.class]" :style="$attrs.style">{{ readText }}</a>
    <span v-else :id="$attrs.id" :class="['text-sm text-ink-4', $attrs.class]" :style="$attrs.style">-</span>
  </template>
  <!-- relative: the visually hidden status text is absolutely positioned and must stay inside the field. -->
  <div v-else :class="[INPUT_SHELL, shellSize(size), 'relative', error || showBad ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', disabled && '!bg-surface-2 text-ink-3 !shadow-none', $attrs.class]"
    :style="[width && { width }, $attrs.style]" :data-valid="state == null ? undefined : String(state)">
    <button ref="trigger" type="button" role="combobox" aria-haspopup="listbox" :aria-expanded="open" :aria-controls="open ? `${uid}-list` : undefined"
      :aria-activedescendant="open ? `${uid}-opt-${hi}` : undefined" :aria-label="countryLabel" :title="countryLabel" :disabled="disabled" data-country
      :class="['flex shrink-0 items-center gap-1 self-stretch rounded-l-[7px] border-r border-line bg-surface-2 pr-1.5 text-[12.5px] font-semibold text-ink-2 outline-none transition-colors hover:bg-surface-3 focus-visible:shadow-[inset_0_0_0_1.5px_var(--color-brand-500)] disabled:text-ink-3 disabled:hover:bg-surface-2 dark:bg-surface-3 dark:hover:bg-line motion-reduce:transition-none',
        size === 'sm' ? '-ml-2.5 pl-2.5' : '-ml-3 pl-3', open && 'bg-surface-3 dark:bg-line']"
      @click="open ? hide() : (trigger.focus(), openMenu())" @keydown="onPickerKey" @blur="open && hide()">
      <Icon v-if="iso === 'ZZ'" name="globe" class="!text-ink-3" /><span v-else class="num">{{ iso }}</span>
      <Icon name="chevron-down" class="!size-3.5" />
    </button>
    <input ref="input" v-bind="rest($attrs)" :id="$attrs.id || uid" :value="shown" type="tel" inputmode="tel" autocomplete="tel"
      :placeholder="hint" :disabled="disabled" :aria-invalid="error || showBad || undefined"
      class="num min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4" @input="onInput" @paste="onPaste" @blur="onBlur" />
    <span v-if="state" :title="stateText" data-state="ok" class="flex shrink-0"><Icon name="check-circle" class="!text-emerald-600 dark:!text-emerald-400" /></span>
    <span v-else-if="showBad" :title="stateText" data-state="bad" class="flex shrink-0"><Icon name="alert-circle" class="!text-red-600 dark:!text-red-400" /></span>
    <span class="sr-only" role="status">{{ stateText }}</span>
    <Teleport to="body">
      <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none">
        <div v-if="open" :id="`${uid}-list`" ref="panel" role="listbox" aria-label="Country" :style="style" class="z-[80] max-h-[312px] overflow-y-auto rounded-xl border border-line bg-surface p-1.5 shadow-lg scrollbar-thin" @mousedown.prevent>
          <div v-for="(c, i) in list" :id="`${uid}-opt-${i}`" :key="c.iso" role="option" :aria-selected="c.iso === iso" :data-hi="i === hi" @click="pick(c)" @mousemove="hi = i"
            :class="['flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13.5px]', i === hi ? 'bg-surface-3' : '', c.iso === iso ? 'font-semibold text-ink' : 'text-ink-2']">
            <span class="flex w-6 shrink-0 text-[11.5px] font-semibold text-ink-3 [&_svg]:size-4"><Icon v-if="c.iso === 'ZZ'" name="globe" /><template v-else>{{ c.iso }}</template></span>
            <span class="min-w-0 flex-1 truncate">{{ c.name }}</span>
            <span class="num shrink-0 text-[12.5px] font-normal text-ink-3">{{ c.dial ? `+${c.dial}` : '+' }}</span>
            <Icon name="check" :class="['!size-4 text-brand-600', c.iso !== iso && 'invisible']" />
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>
