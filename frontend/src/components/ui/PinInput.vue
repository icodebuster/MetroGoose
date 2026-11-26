<script setup>
/**
 * One-time code boxes (two-factor sign in, email verification). v-model is a String; emits `complete` with the code once every box is filled.
 * <PinInput v-model="code" :length="6" :split="3" label="Authentication code" @complete="verify" />
 * Typing moves to the next box, Backspace clears and goes back, arrows / Home / End move, and pasting a code fills every box.
 * numeric (default): digits only; :numeric="false" also takes letters (shown upper case). mask hides the characters.
 * split: a small gap after every N boxes (3 for 123 456). error, disabled, size="sm", autofocus.
 * Exposes focus() (first empty box), e.g. to clear and refocus after a wrong code.
 */
import { nextTick, onMounted, ref, watch } from 'vue'
const props = defineProps({
  length: { type: Number, default: 6 }, numeric: { type: Boolean, default: true }, mask: Boolean, split: Number,
  label: { type: String, default: 'Verification code' }, size: String, error: Boolean, disabled: Boolean, autofocus: Boolean,
})
const model = defineModel({ type: String, default: '' })
const emit = defineEmits(['complete'])

function allowed(c) { return (props.numeric ? /^\d$/ : /^[a-z0-9]$/i).test(c) }
function clean(s) { return [...String(s ?? '')].filter(allowed).join('').toUpperCase() }
const toChars = (s) => Array.from({ length: props.length }, (_, i) => s[i] || '')
const chars = ref(toChars(clean(model.value)))
watch(model, (v) => { if ((v || '') !== chars.value.join('')) chars.value = toChars(clean(v)) })
watch(() => props.length, () => (chars.value = toChars(chars.value.join(''))))

const boxes = []
let lastComplete = ''
function sync() {
  const code = chars.value.join('')
  if (code !== (model.value || '')) model.value = code
  const full = chars.value.every(Boolean)
  if (full && code !== lastComplete) emit('complete', code)
  lastComplete = full ? code : ''
  // Boxes whose text was rejected or replaced keep the browser's value until told otherwise.
  nextTick(() => boxes.forEach((b, i) => { if (b && b.value !== chars.value[i]) b.value = chars.value[i] }))
}
function focusAt(i) {
  nextTick(() => { const b = boxes[Math.max(0, Math.min(props.length - 1, i))]; b?.focus(); b?.select() })
}
/** Fill from box `from`; a full-length code always starts at the first box. */
function fill(from, text) {
  if (!text) return
  const start = text.length >= props.length ? 0 : from
  const next = [...chars.value]
  ;[...text].slice(0, props.length - start).forEach((c, k) => (next[start + k] = c))
  chars.value = next
  sync()
  focusAt(Math.min(start + text.length, props.length - 1))
}
function onInput(i, e) {
  // Typing gives one character in e.data; autofill and some keyboards put the whole code into one box.
  const typed = clean(e.inputType === 'insertText' && e.data ? e.data : e.target.value)
  if (!typed) { if (!e.target.value) chars.value[i] = ''; sync(); return }
  if (typed.length > 1) return fill(i, typed)
  chars.value[i] = typed
  sync()
  if (i < props.length - 1) focusAt(i + 1)
}
function onKey(i, e) {
  if (e.key === 'Backspace') {
    e.preventDefault()
    if (chars.value[i]) chars.value[i] = ''
    else if (i > 0) { chars.value[i - 1] = ''; focusAt(i - 1) }
    sync()
  } else if (e.key === 'Delete') { e.preventDefault(); chars.value[i] = ''; sync() }
  else if (e.key === 'ArrowLeft') { e.preventDefault(); focusAt(i - 1) }
  else if (e.key === 'ArrowRight') { e.preventDefault(); focusAt(i + 1) }
  else if (e.key === 'Home') { e.preventDefault(); focusAt(0) }
  else if (e.key === 'End') { e.preventDefault(); focusAt(props.length - 1) }
}
function onPaste(i, e) { e.preventDefault(); fill(i, clean(e.clipboardData?.getData('text'))) }
// Clicking past the first empty box lands on that empty box, so codes are always typed in order.
function onFocus(i, e) {
  const first = chars.value.findIndex((c) => !c)
  if (first >= 0 && first < i) focusAt(first)
  else e.target.select()
}
/** Focus the first empty box (or the last one when all are filled). */
const focus = () => { const i = chars.value.findIndex((c) => !c); focusAt(i < 0 ? props.length - 1 : i) }
onMounted(() => { if (props.autofocus && !props.disabled) focus() })
defineExpose({ focus })

const BOX = { md: 'h-12 w-10 text-[18px]', sm: 'h-10 w-8 text-[15px]' }
const gapAfter = (i) => props.split && (i + 1) % props.split === 0 && i < props.length - 1
</script>
<template>
  <div role="group" :aria-label="label" :class="['flex max-w-full items-center', size === 'sm' ? 'gap-1.5' : 'gap-2']">
    <template v-for="(c, i) in chars" :key="i">
      <input :ref="(el) => (boxes[i] = el)" :value="c" :type="mask ? 'password' : 'text'" :inputmode="numeric ? 'numeric' : 'text'"
        :autocomplete="i === 0 ? 'one-time-code' : 'off'" :aria-label="`${numeric ? 'Digit' : 'Character'} ${i + 1} of ${length}`" :aria-invalid="error || undefined"
        :disabled="disabled" spellcheck="false" autocapitalize="characters"
        :class="['num min-w-0 shrink rounded-lg border bg-surface text-center font-semibold text-ink shadow-xs caret-brand-500 outline-none transition-colors focus-visible:border-brand-500 focus-visible:focus-ring', BOX[size] || BOX.md,
          error ? 'border-red-300 text-red-700 dark:border-red-500/60 dark:text-red-300' : c ? 'border-ink-4' : 'border-line-strong',
          disabled && '!bg-surface-2 text-ink-3 !shadow-none']"
        @input="onInput(i, $event)" @keydown="onKey(i, $event)" @paste="onPaste(i, $event)" @focus="onFocus(i, $event)" />
      <span v-if="gapAfter(i)" class="h-0.5 w-2 shrink-0 rounded-full bg-line-strong" aria-hidden="true" />
    </template>
  </div>
</template>
