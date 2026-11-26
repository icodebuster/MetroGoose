<script setup>
/**
 * Fixed-format code field: the separators are typed for the user.
 * v-model is the raw value, without them ("84612447903").
 * <MaskedInput v-model="company.abn" preset="abn" v-model:valid="abnOk" aria-label="ABN" />
 * <MaskedInput v-model="tag" mask="AA-####" uppercase />
 * mask: # a digit, A a letter, * a letter or digit; anything else is a literal.
 *   A backslash makes #, A or * a literal ("\AU-####").
 * preset: abn (## ### ### ###), acn (### ### ###), bsb (###-###), postcode (####), tfn (### ### ###).
 *   abn and acn also check the official checksum.
 * validate: (raw) => Boolean, your own check for a complete value. It replaces a preset's checksum.
 * v-model:valid is null while the field is empty, true when the value is complete and passes its check,
 *   and false otherwise. The field shows it: a green tick for a checked value; red once a complete value
 *   fails, or when the user leaves it half typed.
 * `complete` is emitted with { value, valid } when the last character goes in.
 * Typing, deleting and pasting keep the caret in place. Pasted text is stripped to the characters that fit.
 *   Backspace over a separator takes the character before it. A full field takes no more characters.
 * uppercase: letters are stored in capitals.
 * placeholder defaults to the shape of the mask ("00 000 000 000").
 * A formatted v-model ("84 612 447 903") is shown correctly and becomes raw at the first edit.
 * icon: a leading icon. aria-label, id and aria-describedby go to the input; class and style to the field.
 * Exposes focus(). To print or check a code elsewhere:
 *   import { formatMasked, isValidAbn, isValidAcn } from '@/components/ui/maskedText'.
 */
import { computed, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { MASK_PRESETS, compileMask, fillMask, fitMask, maskCaret, readMask } from './maskedText'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  mask: String, preset: String, uppercase: Boolean, validate: Function,
  placeholder: String, icon: String, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: String, default: '' })
const valid = defineModel('valid', { type: Boolean, default: null })
const emit = defineEmits(['complete'])
const uid = useId()
const input = ref(null)

const preset = computed(() => MASK_PRESETS[props.preset] || null)
const c = computed(() => compileMask(props.mask || preset.value?.mask || ''))
const total = computed(() => c.value.slots.length)
const fit = (v) => readMask(c.value, v, { upper: props.uppercase })

const raw = ref(fit(model.value))
const shown = computed(() => fillMask(c.value, raw.value))
watch(model, (v) => { if (v === raw.value) return; const r = fit(v); if (r !== raw.value) raw.value = r }) // our own writes come back unchanged
watch(c, () => { raw.value = fit(model.value) })

/* ---- validity ---- */
const check = computed(() => props.validate || preset.value?.check || null)
const complete = computed(() => total.value > 0 && raw.value.length === total.value)
const passes = (r) => (check.value ? !!check.value(r) : true)
const state = computed(() => (!raw.value ? null : complete.value && passes(raw.value)))
watch(state, (v) => { if (v !== valid.value) valid.value = v }, { immediate: true })
const touched = ref(false) // left with something typed: a half-typed code is then called out
const showOk = computed(() => state.value === true && !!check.value)
const showBad = computed(() => state.value === false && (complete.value || touched.value))
const noun = computed(() => preset.value?.name || 'code')
const stateText = computed(() => (showOk.value ? `Valid ${noun.value}` : !showBad.value ? '' : complete.value ? `Not a valid ${noun.value}` : `Incomplete ${noun.value}`))

/* ---- editing ---- */
/** How many slots sit in the first `i` characters of the shown text. */
const slotsBefore = (i) => { let n = 0; for (const s of c.value.slots) if (s.at < i) n++; return n }
function onInput(e) {
  const el = e.target, now = el.value, prev = shown.value, C = c.value, old = raw.value
  const caret = el.selectionStart ?? now.length
  // The edit replaced a stretch of `prev` with what was typed or pasted: both texts share a head (up to the edit) and a tail (after the caret).
  let tail = now.length - caret
  const tailOk = tail <= prev.length && now.slice(caret) === prev.slice(prev.length - tail)
  if (!tailOk) tail = 0
  let head = 0
  const most = Math.min(caret, prev.length - tail)
  while (head < most && now[head] === prev[head]) head++
  let keep = old.slice(0, slotsBefore(head))
  let after = tailOk ? old.slice(slotsBefore(prev.length - tail)) : ''
  const opts = { upper: props.uppercase }
  // Typed or pasted text only takes the free slots, so a paste never pushes what follows out of the field.
  const typed = readMask(C, now.slice(head, caret), { ...opts, from: keep.length, room: total.value - keep.length - after.length })
  if (!tailOk) after = readMask(C, now.slice(caret), { ...opts, from: keep.length + typed.length })
  const kind = e.inputType || ''
  const back = kind.startsWith('delete') && !kind.includes('Forward')
  // Only separators were deleted: take the character beside them too, or backspace would stall at every space.
  if (kind.startsWith('delete') && !typed && tailOk && now.length < prev.length && keep.length + after.length === old.length) {
    if (back) keep = keep.slice(0, -1); else after = after.slice(1)
  }
  // After a deletion the characters that follow move up and may no longer fit their slot (a letter where a digit goes): those are dropped.
  const next = fitMask(C, keep + typed + after, { ...opts, literals: false })
  // After a backspace, or a character that was turned away, the caret stays where it was instead of stepping over a separator.
  const left = back || (!typed && !kind.startsWith('delete'))
  const n = left ? keep.length : keep.length + typed.length
  // Write the field now, not on the next render, so the caret can be placed in the same turn.
  el.value = fillMask(C, next)
  const pos = maskCaret(C, next, n, left)
  if (document.activeElement === el) el.setSelectionRange(pos, pos)
  touched.value = false
  raw.value = next
  if (next !== model.value) model.value = next
  if (next !== old && next.length === total.value && total.value) emit('complete', { value: next, valid: passes(next) })
}
function onBlur() { touched.value = !!raw.value }
defineExpose({ focus: () => input.value?.focus() })
const locked = computed(() => props.disabled || props.readonly)
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <!-- relative: the visually hidden status text is absolutely positioned and must stay inside the field. -->
  <div :class="[INPUT_SHELL, shellSize(size), 'relative', error || showBad ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none', $attrs.class]"
    :style="[width && { width }, $attrs.style]" :data-valid="state == null ? undefined : String(state)">
    <Icon v-if="icon" :name="icon" />
    <input ref="input" v-bind="rest($attrs)" :id="$attrs.id || uid" :value="shown" type="text" :inputmode="c.numeric ? 'numeric' : undefined" autocomplete="off" spellcheck="false"
      :autocapitalize="uppercase ? 'characters' : 'off'" :placeholder="placeholder ?? c.shape" :disabled="disabled" :readonly="readonly" :aria-invalid="error || showBad || undefined"
      class="num min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4" @input="onInput" @blur="onBlur" />
    <span v-if="showOk" :title="stateText" data-state="ok" class="flex shrink-0"><Icon name="check-circle" class="!text-emerald-600 dark:!text-emerald-400" /></span>
    <span v-else-if="showBad" :title="stateText" data-state="bad" class="flex shrink-0"><Icon name="alert-circle" class="!text-red-600 dark:!text-red-400" /></span>
    <span class="sr-only" role="status">{{ stateText }}</span>
  </div>
</template>
