<script setup>
/**
 * Click-to-edit value for detail pages: it reads as text until it is clicked, then becomes a field in the same place.
 * <InlineEdit v-model="project.name" label="Project name" :validate="(v) => !!v || 'A project needs a name'" @save="toast('Project renamed')" />
 * <InlineEdit v-model="stage" type="select" :options="STAGES" label="Stage"><template #display="{ value }"><StatusBadge :text="value" /></template></InlineEdit>
 * type: text (default) | textarea | number | select. options: for select, strings or [{ label, value }] as <SelectInput> takes them.
 * To start editing: click, Enter, Space or F2. Enter saves (Cmd / Ctrl + Enter in a textarea) and Esc cancels and restores.
 * Leaving the field saves too, unless save-on-blur is false; then it stays open until Enter, Esc, or the tick and cross inside the field.
 * A select opens its menu straight away and saves as soon as an option is picked; closing the menu without picking cancels.
 * placeholder: shown while the value is empty ("Add a description"). format: (value) => display text, for money, units or dates.
 * validate: (value) => true, or the message to show under the field. It blocks the save.
 * save: optional async (value, previous) => ... While it runs the field is disabled and shows a spinner; if it rejects, the field stays open with the error.
 * Emits `save` { value, previous } once the value is stored, and `cancel`. An unchanged value just closes the field.
 * Text is trimmed. number: v-model is a Number, or null when the field is emptied. After Enter, Esc, the tick or the cross, focus returns to the text.
 * readonly: plain text, no editing. label: accessible name for the text and the field. size: sm | md (default) | lg (page titles).
 * #display="{ value, text }": rich display for a filled value (a badge, a person). Exposes edit().
 * The hover box and the field reach 9px beyond the text on each side, so the text lines up with a label above it and does not move
 * when the field opens. Leave that much room around it, and in a flex row give it flex-1 and min-w-0.
 */
import { computed, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import SelectInput from './SelectInput.vue'
import Spinner from './Spinner.vue'
const props = defineProps({
  type: { type: String, default: 'text' },
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: 'Add a value' },
  format: Function,
  validate: Function,
  save: Function,
  saveOnBlur: { type: Boolean, default: true },
  readonly: Boolean,
  label: String,
  size: { type: String, default: 'md' },
})
const emit = defineEmits(['save', 'cancel'])
const model = defineModel({ type: [String, Number], default: '' })
const errId = 'ie-' + useId()
const root = ref(null), display = ref(null), field = ref(null), selectWrap = ref(null)
const editing = ref(false), saving = ref(false), error = ref('')
const draft = ref('')
const KEY = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || '') ? '⌘' : 'Ctrl'

const blank = (v) => v == null || v === ''
function optionLabel(v) {
  const o = props.options.find((x) => (x && typeof x === 'object' ? x.value ?? x.label : x) === v)
  return o == null ? String(v) : typeof o === 'object' ? String(o.label) : String(o)
}
const text = computed(() => {
  const v = model.value
  if (blank(v)) return ''
  if (props.format) return String(props.format(v) ?? '')
  return props.type === 'select' ? optionLabel(v) : String(v)
})

// The textarea grows with its text up to MAX px, then scrolls.
const MAX = 240
function grow() {
  const el = field.value
  if (!el || props.type !== 'textarea') return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, MAX) + 'px'
  el.style.overflowY = el.scrollHeight > MAX ? 'auto' : 'hidden'
}
function focusField() { (props.type === 'select' ? selectWrap.value?.querySelector('button') : field.value)?.focus() }

async function edit() {
  if (props.readonly || editing.value) return
  draft.value = props.type === 'select' ? model.value ?? '' : blank(model.value) ? '' : String(model.value)
  error.value = ''
  editing.value = true
  await nextTick()
  if (props.type === 'select') return openMenu()
  const el = field.value
  if (!el) return
  el.focus()
  if (props.type === 'textarea') { grow(); el.setSelectionRange(el.value.length, el.value.length) } else el.select()
}

/** The draft as the value to store, or the reason it cannot be read. */
function parsed() {
  if (props.type === 'select') return { value: draft.value }
  if (props.type !== 'number') return { value: String(draft.value).trim() }
  const t = String(draft.value).replace(/[\s,]/g, '')
  if (!t) return { value: null }
  const n = Number(t)
  return Number.isFinite(n) ? { value: n } : { error: 'Enter a number' }
}
function problem(p) {
  if (p.error) return p.error
  const r = props.validate ? props.validate(p.value) : true
  return r === false ? 'This value is not valid' : typeof r === 'string' ? r : ''
}
const failText = (e) => (typeof e === 'string' && e) || e?.message || 'Could not save. Try again.'

/** from: 'key' (Enter, the tick, a picked option) returns focus to the text afterwards; 'blur' leaves focus where the user put it. */
async function commit(from = 'key') {
  if (!editing.value || saving.value) return
  const p = parsed(), previous = model.value
  if (!p.error && (p.value === previous || (blank(p.value) && blank(previous)))) return close(from === 'key')
  const msg = problem(p)
  if (msg) { error.value = msg; if (from === 'key') focusField(); return }
  if (props.save) {
    saving.value = true
    try { await props.save(p.value, previous) } catch (e) {
      saving.value = false
      error.value = failText(e)
      await nextTick() // the field is enabled again
      if (from === 'key') focusField()
      return
    }
    saving.value = false
  }
  model.value = p.value
  close(from === 'key')
  emit('save', { value: p.value, previous })
}
function close(refocus) {
  editing.value = false
  error.value = ''
  unwatchMenu()
  if (refocus) nextTick(() => display.value?.focus())
}
function cancel() {
  if (!editing.value || saving.value) return
  close(true)
  emit('cancel')
}

function onDisplayKey(e) {
  if (e.target !== e.currentTarget || !['Enter', ' ', 'F2'].includes(e.key)) return
  e.preventDefault()
  edit()
}
function onKey(e) {
  if (e.isComposing) return
  if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cancel() }
  else if (e.key === 'Enter' && props.type !== 'select' && (props.type !== 'textarea' || e.metaKey || e.ctrlKey)) { e.preventDefault(); commit('key') }
}
function onInput() { grow(); if (error.value) error.value = problem(parsed()) }
function onFocusOut(e) {
  // Only the field leaving counts: the text itself also fires focusout when it is swapped for the field.
  if (!editing.value || saving.value || !props.saveOnBlur || e.target !== field.value) return
  if (root.value?.contains(e.relatedTarget)) return
  commit('blur')
}

// Select: the menu belongs to <SelectInput>. It is opened on entry, and when it closes with nothing picked the edit is cancelled.
let menuWatch = null
function unwatchMenu() { menuWatch?.disconnect(); menuWatch = null }
function openMenu() {
  const btn = selectWrap.value?.querySelector('button')
  if (!btn) return
  btn.click()
  unwatchMenu()
  if (typeof MutationObserver === 'undefined') return
  menuWatch = new MutationObserver(() => {
    if (btn.getAttribute('aria-expanded') === 'false' && editing.value && !saving.value && !error.value && draft.value === (model.value ?? '')) cancel()
  })
  menuWatch.observe(btn, { attributes: true, attributeFilter: ['aria-expanded'] })
}
function onPick(v) { draft.value = v; commit('key') }

watch(() => props.readonly, (v) => { if (v && editing.value && !saving.value) close(false) })
onBeforeUnmount(unwatchMenu)
defineExpose({ edit })

const TEXT = { sm: 'text-[13px] leading-[18px]', md: 'text-sm leading-5', lg: 'text-lg font-semibold leading-[26px] tracking-[-0.01em]' }
// The text and the field share a height and a top padding, so nothing jumps when one replaces the other.
const H = { sm: 'min-h-7', md: 'min-h-8', lg: 'min-h-10' }
const PY = { sm: 'py-1', md: 'py-[5px]', lg: 'py-1.5' }
// <SelectInput> brings its own sizes: these line its text and height up with the display text.
const SELECT = { sm: '!min-h-7', md: '!text-sm', lg: '!min-h-10 !text-lg !font-semibold tracking-[-0.01em]' }
const MINI = 'grid size-6 shrink-0 place-items-center rounded-md hover:bg-surface-3 focus-visible:focus-ring [&_svg]:size-3.5'
</script>
<template>
  <div ref="root" :class="['min-w-0 max-w-full', TEXT[size] || TEXT.md]" @focusout="onFocusOut">
    <!-- Read only: the value as plain text -->
    <div v-if="readonly" :class="['flex items-start border-y border-transparent', H[size] || H.md, PY[size] || PY.md]">
      <span v-if="text" :class="['min-w-0 text-ink [overflow-wrap:anywhere]', type === 'textarea' && 'whitespace-pre-wrap']"><slot name="display" :value="model" :text="text">{{ text }}</slot></span>
      <span v-else class="font-normal text-ink-4">Not set</span>
    </div>

    <!-- Display: text that turns into the field -->
    <div v-else-if="!editing" ref="display" role="button" tabindex="0" :aria-label="label ? `${label}: ${text || 'empty'}. Edit` : undefined" @click="edit" @keydown="onDisplayKey"
      :class="['group/ie -mx-[9px] inline-flex max-w-[calc(100%+18px)] cursor-text items-start gap-1.5 rounded-lg border border-transparent px-2 align-top outline-none transition-colors hover:bg-surface-3 focus-visible:border-brand-500 focus-visible:focus-ring', H[size] || H.md, PY[size] || PY.md]">
      <span v-if="text" :class="['min-w-0 text-ink [overflow-wrap:anywhere]', type === 'textarea' && 'whitespace-pre-wrap']"><slot name="display" :value="model" :text="text">{{ text }}</slot></span>
      <span v-else class="min-w-0 font-normal text-ink-4">{{ placeholder }}</span>
      <span :class="['grid shrink-0 place-items-center text-ink-4 opacity-0 transition-opacity group-hover/ie:opacity-100 group-focus-visible/ie:opacity-100 [@media(hover:none)]:opacity-70 [&_svg]:size-3.5', size === 'lg' ? 'h-[26px]' : size === 'sm' ? 'h-[18px]' : 'h-5']"><Icon name="edit" /></span>
    </div>

    <!-- Edit: select -->
    <div v-else-if="type === 'select'" ref="selectWrap" class="-mx-[9px] flex w-[calc(100%+18px)] items-center gap-1" @keydown="onKey">
      <SelectInput :model-value="draft" :options="options" :placeholder="placeholder" :size="size === 'lg' ? undefined : 'sm'" :disabled="saving" :error="!!error"
        :aria-label="label" :aria-describedby="error ? errId : undefined" :class="['min-w-0 flex-1 !px-2', SELECT[size] || SELECT.md]" @update:model-value="onPick" />
      <Spinner v-if="saving" size="sm" class="mx-1 shrink-0" />
      <button v-else type="button" tabindex="-1" aria-label="Cancel" title="Cancel (Esc)" :class="[MINI, 'text-ink-3 hover:text-ink']" @mousedown.prevent @click="cancel"><Icon name="x" /></button>
    </div>

    <!-- Edit: text, number, textarea -->
    <div v-else @keydown="onKey"
      :class="['-mx-[9px] flex w-[calc(100%+18px)] rounded-lg border bg-surface px-2 shadow-xs focus-within:focus-ring', type === 'textarea' ? 'flex-col' : 'items-center gap-1',
        error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong focus-within:border-brand-500', saving && '!bg-surface-2 !shadow-none', type !== 'textarea' && (H[size] || H.md)]">
      <textarea v-if="type === 'textarea'" ref="field" v-model="draft" rows="2" :placeholder="placeholder" :disabled="saving" :aria-label="label" :aria-invalid="!!error || undefined" :aria-describedby="error ? errId : undefined"
        :class="['block w-full resize-none bg-transparent text-ink outline-none placeholder:font-normal placeholder:text-ink-4 disabled:text-ink-3', PY[size] || PY.md]" @input="onInput" />
      <input v-else ref="field" v-model="draft" type="text" :inputmode="type === 'number' ? 'decimal' : undefined" autocomplete="off" :placeholder="placeholder" :disabled="saving"
        :aria-label="label" :aria-invalid="!!error || undefined" :aria-describedby="error ? errId : undefined"
        :class="['min-w-0 flex-1 self-stretch bg-transparent text-ink outline-none placeholder:font-normal placeholder:text-ink-4 disabled:text-ink-3', type === 'number' && 'num']" @input="onInput" />
      <div :class="['-mr-1 flex shrink-0 items-center gap-0.5', type === 'textarea' && 'pb-1']">
        <span v-if="type === 'textarea'" class="mr-auto truncate text-[11.5px] font-normal leading-4 tracking-normal text-ink-4">{{ KEY }} + Enter to save</span>
        <Spinner v-if="saving" size="sm" class="mx-1" />
        <template v-else>
          <button type="button" tabindex="-1" aria-label="Save" :title="type === 'textarea' ? `Save (${KEY} + Enter)` : 'Save (Enter)'" :class="[MINI, 'text-brand-700 hover:!bg-brand-50']" @mousedown.prevent @click="commit('key')"><Icon name="check" /></button>
          <button type="button" tabindex="-1" aria-label="Cancel" title="Cancel (Esc)" :class="[MINI, 'text-ink-3 hover:text-ink']" @mousedown.prevent @click="cancel"><Icon name="x" /></button>
        </template>
      </div>
    </div>

    <p v-if="editing && error && !readonly" :id="errId" role="alert" class="mt-1 text-[12.5px] font-normal leading-[17px] tracking-normal text-red-700 dark:text-red-300">{{ error }}</p>
    <span v-if="saving" class="sr-only" role="status">Saving</span>
  </div>
</template>
