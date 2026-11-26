<script setup>
/**
 * Single-select that can search a server: type, wait for the answers, pick one. For a short fixed list use SelectInput.
 * <Combobox v-model="companyId" v-model:option="company" :search="findCompanies" :initial="recent" placeholder="Search companies..." clearable creatable @create="addCompany" />
 * search: async (query) => options. It is called `debounce` ms (default 250) after the last key press, once `min-chars` are typed
 *   (default 1 with search, 0 with options). A slow answer to an older query is dropped. Or pass `options`: a local list, filtered on label and sub.
 * Options are strings or { value, label, sub?, icon?, avatar?, group? }. group puts rows under headings. avatar is a person's name, or true to use the label.
 * initial: options offered before anything is typed (recent or suggested), under the `initial-label` heading.
 * v-model is the value. Its option may not be loaded, so the field takes its text from v-model:option (the whole object),
 *   else from an option it has already seen, else from `label`.
 * creatable: a Create "Foo" row when no option has exactly that text. @create gets the text. Return the new option, or a promise of it,
 *   and it is picked; the row shows a spinner while the promise is pending and offers to try again if it rejects. Return nothing to set v-model yourself.
 * clearable, icon, size="sm", error, disabled and width work as on SelectInput. empty-text and error-text reword the two messages.
 * Keys: type to search, Up / Down / Home / End move, Enter picks (or retries a failed search), Esc closes and puts the text back, Tab leaves without picking.
 * aria-label, id and aria-describedby go to the input; class and style to the field. Exposes focus().
 */
defineOptions({ inheritAttrs: false })
import { computed, getCurrentInstance, nextTick, ref, useId, watch } from 'vue'
import Avatar from './Avatar.vue'
import Icon from './Icon.vue'
import Spinner from './Spinner.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { reflow, useListNav, useLookup } from './comboLookup'

const props = defineProps({
  options: { type: Array, default: () => [] },
  search: Function,
  initial: { type: Array, default: () => [] },
  initialLabel: { type: String, default: 'Suggested' },
  label: String,
  placeholder: { type: String, default: 'Search...' },
  icon: String,
  minChars: Number,
  debounce: { type: Number, default: 250 },
  creatable: Boolean,
  createText: { type: String, default: 'Create' },
  clearable: Boolean,
  disabled: Boolean,
  error: Boolean,
  size: String,
  width: String,
  emptyText: { type: String, default: 'No matches' },
  errorText: { type: String, default: 'Could not load.' },
})
const model = defineModel({ type: [String, Number], default: null })
const option = defineModel('option', { type: Object, default: null })
defineEmits(['create'])
const inst = getCurrentInstance()
const uid = 'cb-' + useId()

const norm = (x) => (x && typeof x === 'object'
  ? { ...x, value: x.value ?? x.label, label: String(x.label ?? x.value), raw: x }
  : { value: x, label: String(x), raw: { value: x, label: String(x) } })
const localOpts = computed(() => props.options.map(norm))
const initialOpts = computed(() => props.initial.map(norm))

// The parent owns v-model, so right after a pick model.value is still the old value: the field works from its own copy.
const cur = ref(model.value ?? null)
const curOpt = ref(option.value ?? null)
watch(model, (v) => (cur.value = v ?? null))
watch(option, (v) => (curOpt.value = v ?? null))
const seen = new Map() // every option that has been listed, so a picked one keeps its label after the list moves on
const current = computed(() => {
  const v = cur.value
  if (v == null || v === '') return null
  if (curOpt.value && norm(curOpt.value).value === v) return norm(curOpt.value)
  return localOpts.value.find((o) => o.value === v) || initialOpts.value.find((o) => o.value === v) || seen.get(v) || { value: v, label: props.label ?? String(v) }
})

/* ---- the text box: it shows the picked label until the user edits it; only edited text is a query ---- */
const text = ref('')
const typing = ref(false)
const q = computed(() => (typing.value ? text.value.trim() : ''))
function sync() { typing.value = false; text.value = current.value?.label ?? '' }
watch(current, () => { if (!typing.value) sync() }, { immediate: true })

const { open, trigger, panel, style, show, hide } = usePopover()
const input = ref(null), listEl = ref(null)
const remote = computed(() => typeof props.search === 'function')
const min = computed(() => props.minChars ?? (remote.value ? 1 : 0))
const { results, state: lookState, run, retry, reset } = useLookup(() => props.search, () => props.debounce)

/** initial: the suggestions. hint: not enough typed. list: the local options. loading | done | failed: a search. */
const view = computed(() => {
  if (!q.value && initialOpts.value.length) return 'initial'
  if (q.value.length < min.value) return 'hint'
  if (!remote.value) return 'list'
  return lookState.value === 'idle' ? 'loading' : lookState.value
})
const found = computed(() => {
  if (view.value === 'initial') return initialOpts.value
  if (view.value === 'done') return results.value.map(norm)
  if (view.value !== 'list') return []
  const t = q.value.toLowerCase()
  return t ? localOpts.value.filter((o) => `${o.label} ${o.sub || ''}`.toLowerCase().includes(t)) : localOpts.value
})
watch(found, (list) => list.forEach((o) => seen.set(o.value, o)), { immediate: true })
/** Rows under their headings, in the order the headings first appear. n is the row's place in the whole list. */
const sections = computed(() => {
  const out = []
  for (const o of found.value) {
    const label = view.value === 'initial' ? props.initialLabel : o.group || ''
    let s = out.find((x) => x.label === label)
    if (!s) out.push((s = { label, rows: [] }))
    s.rows.push(o)
  }
  let n = 0
  return out.map((s) => ({ label: s.label, rows: s.rows.map((o) => ({ o, n: n++ })) }))
})
const flat = computed(() => sections.value.flatMap((s) => s.rows))
const canCreate = computed(() => props.creatable && !!q.value && (view.value === 'list' || view.value === 'done')
  && !found.value.some((o) => o.label.toLowerCase() === q.value.toLowerCase()))
const rowCount = computed(() => flat.value.length + (canCreate.value ? 1 : 0))
const { hi, key: navKey, scroll } = useListNav(() => rowCount.value, listEl)
const hint = computed(() => (min.value > 1 ? `Type ${min.value} or more characters to search` : 'Type to search'))
const said = computed(() => (['initial', 'list', 'done'].includes(view.value) ? (flat.value.length ? `${flat.value.length} ${flat.value.length === 1 ? 'option' : 'options'}` : props.emptyText) : ''))

function refresh() {
  if (!remote.value) return
  if (view.value === 'initial' || q.value.length < min.value) reset()
  else run(q.value, !q.value)
}
function aim() { hi.value = Math.max(0, typing.value ? 0 : flat.value.findIndex((r) => r.o.value === cur.value)); scroll() }
watch(q, () => { creating.value = ''; if (open.value) refresh() })
watch([flat, canCreate], () => { if (open.value) { aim(); reflow() } })
watch(view, () => { if (open.value) reflow() })

async function openMenu(keepText) {
  if (props.disabled || open.value) return
  if (!keepText) typing.value = false
  await show()
  refresh()
  aim()
}
// Closed by a pick, Esc, Tab or a click elsewhere: whatever was typed gives way to the label of the value.
watch(open, (v) => { if (!v) { sync(); reset(); creating.value = '' } })

function commit(v, o) {
  cur.value = v; curOpt.value = o
  model.value = v; option.value = o
  nextTick(() => { cur.value = model.value ?? null }) // a parent that refused the change wins
}
function pick(o) {
  seen.set(o.value, o)
  commit(o.value, o.raw)
  sync()
  hide()
  reselect()
}
// Focus stays in the box after a pick: select the label, so the next thing typed starts a new search instead of adding to it.
function reselect() { nextTick(() => { if (document.activeElement === input.value) input.value.select() }) }
function clear() {
  commit(null, null)
  sync()
  input.value?.focus()
  if (open.value) refresh()
}

/* ---- create: the listener may return the new option, or a promise of it ---- */
const creating = ref('') // '' | busy | failed
async function create() {
  const name = q.value
  if (!name || creating.value === 'busy') return
  creating.value = 'busy'
  try {
    const out = (await Promise.all([].concat(inst?.vnode?.props?.onCreate || []).map((h) => h(name)))).find((r) => r != null && r !== false)
    creating.value = ''
    if (out != null) pick(norm(out)); else hide()
  } catch { creating.value = 'failed' }
}
function choose(n) {
  if (creating.value === 'busy') return
  if (n < flat.value.length) pick(flat.value[n].o)
  else if (canCreate.value) create()
}

function onInput(e) { text.value = e.target.value; typing.value = true; if (!open.value) openMenu(true) }
function onKey(e) {
  if (e.isComposing || props.disabled) return
  if (!open.value) { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); openMenu() } return }
  if (navKey(e)) return
  if (e.key === 'Enter') { e.preventDefault(); if (view.value === 'failed') retry(); else choose(hi.value) }
  else if (e.key === 'Tab') hide()
}
// The panel never takes focus (its mousedown is cancelled), so the input losing focus means the user has left.
function onBlur() { if (open.value) hide() }
function onShellDown(e) { if (props.disabled) return; if (e.target !== input.value) { e.preventDefault(); input.value?.focus() } }
const rest = ({ class: _c, style: _s, ...a }) => a
defineExpose({ focus: () => input.value?.focus() })
const ROW = 'flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13.5px]'
</script>
<template>
  <div ref="trigger" :style="[width && { width }, $attrs.style]" @mousedown="onShellDown" @click="openMenu()"
    :class="[INPUT_SHELL, shellSize(size), 'cursor-text', open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', disabled && '!cursor-not-allowed !bg-surface-2 !shadow-none dark:text-ink-3', $attrs.class]">
    <Avatar v-if="current?.avatar && !typing" :name="current.avatar === true ? current.label : current.avatar" size="xs" />
    <Icon v-else-if="(!typing && current?.icon) || icon" :name="(!typing && current?.icon) || icon" :class="open && '!text-brand-600'" />
    <input ref="input" v-bind="rest($attrs)" :id="$attrs.id || `${uid}-input`" :value="text" type="text" role="combobox" aria-autocomplete="list" aria-haspopup="listbox"
      :aria-expanded="open" :aria-controls="open ? `${uid}-list` : undefined" :aria-activedescendant="open && rowCount ? `${uid}-${hi}` : undefined" :aria-invalid="error || undefined"
      :placeholder="placeholder" :disabled="disabled" :readonly="creating === 'busy'" autocomplete="off" autocapitalize="off" spellcheck="false"
      class="min-w-0 flex-1 truncate bg-transparent outline-none placeholder:text-ink-4 disabled:cursor-not-allowed"
      @input="onInput" @keydown="onKey" @focus="$event.target.select()" @blur="onBlur" />
    <button v-if="clearable && current && !disabled" type="button" tabindex="-1" title="Clear" aria-label="Clear" class="grid size-5 shrink-0 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5" @click.stop="clear"><Icon name="x" /></button>
    <span v-if="open && view === 'loading'" class="grid size-4 shrink-0 place-items-center [&_svg]:!text-brand-500" data-busy><Spinner size="sm" /></span>
    <button v-else type="button" tabindex="-1" :disabled="disabled" :aria-label="open ? 'Hide options' : 'Show options'" class="grid shrink-0 place-items-center disabled:cursor-not-allowed" @click.stop="open ? hide() : openMenu()">
      <Icon name="chevrons-up-down" :class="['!size-4', open && '!text-brand-600']" />
    </button>
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none">
      <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" data-combobox-panel @mousedown.prevent>
        <div v-show="flat.length || !canCreate" ref="listEl" class="max-h-64 overflow-y-auto overscroll-contain p-1.5">
          <div :id="`${uid}-list`" role="listbox" :aria-label="$attrs['aria-label'] || placeholder" :aria-owns="canCreate ? `${uid}-${flat.length}` : undefined">
            <div v-for="(s, si) in sections" :key="s.label" role="group" :aria-labelledby="s.label ? `${uid}-g${si}` : undefined">
              <div v-if="s.label" :id="`${uid}-g${si}`" class="eyebrow px-2.5 pb-1 pt-2 !text-ink-4">{{ s.label }}</div>
              <div v-for="row in s.rows" :id="`${uid}-${row.n}`" :key="row.o.value" role="option" :aria-selected="row.n === hi" :data-hi="row.n === hi" :data-value="row.o.value"
                :class="[ROW, row.n === hi && 'bg-surface-3', row.o.value === cur ? 'font-semibold text-ink' : 'text-ink-2']" @mousemove="hi = row.n" @click="pick(row.o)">
                <Avatar v-if="row.o.avatar" :name="row.o.avatar === true ? row.o.label : row.o.avatar" size="sm" />
                <Icon v-else-if="row.o.icon" :name="row.o.icon" class="!size-4 text-ink-3" />
                <span class="min-w-0 flex-1"><span class="block truncate">{{ row.o.label }}</span><span v-if="row.o.sub" class="block truncate text-xs font-normal text-ink-3">{{ row.o.sub }}</span></span>
                <Icon v-if="row.o.value === cur" name="check" class="!size-4 text-brand-600" />
              </div>
            </div>
          </div>
          <div v-if="view === 'loading'" class="px-2.5 py-2.5" data-state="loading"><Spinner size="sm" label="Searching..." /></div>
          <div v-else-if="view === 'failed'" role="alert" data-state="failed" class="flex flex-wrap items-center gap-x-2 gap-y-1 px-2.5 py-2.5 text-[13px] font-medium text-red-700 dark:text-red-300 [&_svg]:size-4">
            <Icon name="alert-circle" /><span class="min-w-0 flex-1">{{ errorText }}</span>
            <button type="button" tabindex="-1" class="rounded-md border border-line-strong bg-surface px-2 py-1 text-[12.5px] font-semibold text-ink-2 shadow-xs hover:bg-surface-2 hover:text-ink dark:hover:bg-surface-3" @click="retry()">Retry</button>
          </div>
          <div v-else-if="view === 'hint'" data-state="hint" class="px-3 py-5 text-center text-[13px] text-ink-3">{{ hint }}</div>
          <div v-else-if="!flat.length && !canCreate" data-state="empty" class="px-3 py-5 text-center text-[13px] text-ink-3">{{ emptyText }}<template v-if="q"> for "<b class="font-semibold text-ink [overflow-wrap:anywhere]">{{ q }}</b>"</template></div>
        </div>
        <!-- Always in reach, however long the list: the Create row sits under the scroll area. -->
        <div v-if="canCreate" :class="['p-1.5', flat.length && 'border-t border-line']">
          <div :id="`${uid}-${flat.length}`" role="option" :aria-selected="hi === flat.length" :data-hi="hi === flat.length" data-create :aria-disabled="creating === 'busy' || undefined"
            :class="[ROW, 'font-medium [&_svg]:size-4', creating === 'failed' ? 'text-red-700 dark:text-red-300' : 'text-brand-700', hi === flat.length && (creating === 'failed' ? 'bg-red-50 dark:bg-red-500/15' : 'bg-brand-50')]"
            @mousemove="hi = flat.length" @click="create">
            <Spinner v-if="creating === 'busy'" size="sm" /><Icon v-else :name="creating === 'failed' ? 'alert-circle' : 'plus'" />
            <span class="min-w-0 flex-1 truncate">{{ creating === 'busy' ? `Creating "${q}"...` : creating === 'failed' ? `Could not create "${q}". Try again` : `${createText} "${q}"` }}</span>
          </div>
        </div>
        <span class="sr-only" aria-live="polite">{{ said }}</span>
      </div>
    </Transition>
  </Teleport>
</template>
