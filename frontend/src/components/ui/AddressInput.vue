<script setup>
/**
 * Australian address entry: one search box, then the structured fields it fills, which stay editable.
 * <AddressInput v-model="venue.address" :search="findAddress" required />
 * search: async (query) => [{ label, line1, line2?, suburb, state, postcode, country }]. It is called `debounce` ms (default 300) after the last
 *   key press, once `min-chars` are typed (default 3); a slow answer to an older query is dropped. Without `search` there is no box, only the fields.
 * v-model is the address object { line1, line2, suburb, state, postcode, country }, or null while there is none. Every edit emits a new object.
 * Picking a suggestion fills the fields. "Enter manually" (the last row of the list, and the link under the box) opens them empty. Clear takes the address away.
 * Checks, when the country is Australia: the state must be one of `states` and the postcode 4 digits. required: line 1, suburb, state and postcode must be filled.
 *   A problem shows under its field once the field has been left. Exposes validate(): shows every problem, focuses the first and returns [{ key, message }].
 * compact: a filled address is one line with an Edit button. Edit opens the box and the fields; Done checks them and closes them again.
 * size="sm", error (red border on the search box), disabled (a filled address shows its fields only, greyed), width. states and countries replace the two lists (the first country is the default).
 * Emits pick (the suggestion) and manual. Keys in the search box: Up / Down / Home / End move, Enter picks, Esc closes.
 * aria-label, id and aria-describedby go to the search input; class and style to the wrapper.
 */
defineOptions({ inheritAttrs: false })
import { computed, nextTick, reactive, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
import Spinner from './Spinner.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { reflow, useListNav, useLookup } from './comboLookup'

const props = defineProps({
  search: Function,
  compact: Boolean,
  required: Boolean,
  placeholder: { type: String, default: 'Search for an address...' },
  minChars: { type: Number, default: 3 },
  debounce: { type: Number, default: 300 },
  states: { type: Array, default: () => ['ACT', 'NSW', 'NT', 'QLD', 'SA', 'TAS', 'VIC', 'WA'] },
  countries: { type: Array, default: () => ['Australia', 'New Zealand'] },
  disabled: Boolean,
  error: Boolean,
  size: String,
  width: String,
})
const model = defineModel({ type: Object, default: null })
const emit = defineEmits(['pick', 'manual'])
const uid = 'addr-' + useId()
const root = ref(null)

const KEYS = ['line1', 'line2', 'suburb', 'state', 'postcode', 'country']
const blank = () => ({ line1: '', line2: '', suburb: '', state: '', postcode: '', country: props.countries[0] || 'Australia' })
/** The six fields as strings, with anything else the object carries (an id, a type) left as it is. */
const tidy = (a) => (a ? { ...a, ...Object.fromEntries(KEYS.map((k) => [k, a[k] == null ? blank()[k] : String(a[k])])) } : null)
const isFilled = (a) => !!a && ['line1', 'line2', 'suburb', 'state', 'postcode'].some((k) => String(a[k] ?? '').trim())
// The parent owns v-model, so the fields work from their own copy and every change is built from it, never from model.value.
const addr = ref(tidy(model.value))
watch(model, (v) => (addr.value = tidy(v)), { deep: true })
function commit(next) { addr.value = next; model.value = next }
const filled = computed(() => isFilled(addr.value))
const au = computed(() => (addr.value?.country ?? blank().country) === 'Australia')
const line = computed(() => {
  const a = addr.value
  if (!a) return ''
  return [a.line1, a.line2, [a.suburb, a.state, a.postcode].filter(Boolean).join(' '), a.country !== blank().country && a.country].filter(Boolean).join(', ')
})

/* ---- which part is on screen: the one-line summary (compact), the search box, the fields ---- */
const expanded = ref(!props.compact && (filled.value || !props.search))
const collapsed = computed(() => props.compact && !expanded.value && filled.value)
watch(filled, (v) => { if (v && !props.compact) expanded.value = true }) // an address set from outside shows its fields
const later = (fn) => setTimeout(fn, 0) // a key press that opened the fields must not land in the field that takes focus
const focusField = (key) => root.value?.querySelector(`[data-field="${key}"]`)?.focus()
function manual() {
  hide()
  text.value = ''
  touched.clear(); showAll.value = false
  commit({ ...addr.value, ...blank() })
  expanded.value = true
  emit('manual')
  later(() => focusField('line1'))
}
function edit() { expanded.value = true; later(() => (input.value || root.value?.querySelector('[data-field="line1"]'))?.focus()) }
function done() {
  if (!filled.value) { clear(); return }
  if (validate().length) return
  expanded.value = false
  later(() => root.value?.querySelector('[data-edit]')?.focus())
}
function clear() {
  touched.clear(); showAll.value = false
  commit(null)
  expanded.value = !props.compact && !props.search
  status.value = 'Address cleared'
  later(() => input.value?.focus())
}

/* ---- the structured fields ---- */
const NAMES = { 'australian capital territory': 'ACT', 'new south wales': 'NSW', 'northern territory': 'NT', queensland: 'QLD', 'south australia': 'SA', tasmania: 'TAS', victoria: 'VIC', 'western australia': 'WA' }
/** 'vic' or 'Victoria' -> 'VIC' when that is one of the states; anything else is kept as typed, for the check to flag. */
function stateCode(s) {
  const t = String(s ?? '').trim()
  const code = props.states.find((x) => x.toLowerCase() === t.toLowerCase()) || NAMES[t.toLowerCase()]
  return code && props.states.includes(code) ? code : t
}
function set(key, value) { commit({ ...(addr.value || blank()), [key]: value }) }
const fields = computed(() => [
  { key: 'line1', label: 'Address line 1', span: 'col-span-full', placeholder: 'Street number and name', req: props.required, auto: 'address-line1' },
  { key: 'line2', label: 'Address line 2', span: 'col-span-full', placeholder: 'Unit, level, building', opt: true, auto: 'address-line2' },
  { key: 'suburb', label: 'Suburb', span: 'col-span-2', placeholder: 'e.g. South Wharf', req: props.required, auto: 'address-level2' },
  { key: 'state', label: au.value ? 'State' : 'State or region', span: 'col-span-1', options: au.value ? props.states : null, empty: 'Select', req: props.required && au.value, auto: 'address-level1' },
  { key: 'postcode', label: 'Postcode', span: 'col-span-1', placeholder: au.value ? '3000' : '', numeric: true, max: au.value ? 4 : 10, req: props.required, auto: 'postal-code' },
  { key: 'country', label: 'Country', span: 'col-span-2', options: [...new Set([...props.countries, addr.value?.country].filter(Boolean))], auto: 'country-name' },
])
function problemOf(key) {
  const a = addr.value || blank(), v = String(a[key] ?? '').trim()
  if (key === 'state' && au.value && v && !props.states.includes(v)) return 'Pick a state from the list'
  if (key === 'postcode' && au.value && v && !/^\d{4}$/.test(v)) return 'Postcode must be 4 digits'
  if (props.required && !v && (key === 'line1' || key === 'suburb' || key === 'postcode' || (key === 'state' && au.value))) return `${fields.value.find((f) => f.key === key).label} is required`
  return ''
}
const problems = computed(() => (addr.value || props.required ? KEYS.map((key) => ({ key, message: problemOf(key) })).filter((p) => p.message) : []))
const touched = reactive(new Set())
const showAll = ref(false)
const shown = (key) => (showAll.value || touched.has(key) ? problemOf(key) : '')
function validate() {
  showAll.value = true
  const list = problems.value
  if (list.length) {
    if (!addr.value) commit(blank())
    expanded.value = true
    nextTick(() => focusField(list[0].key))
  }
  return list
}
defineExpose({ validate, focus: () => (input.value || root.value?.querySelector('[data-field], [data-edit]'))?.focus() })

/* ---- the search box and its suggestions ---- */
const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 260 })
const input = ref(null), listEl = ref(null)
const text = ref('')
const status = ref('')
const q = computed(() => text.value.trim())
const { results, state: lookState, run, retry, reset } = useLookup(() => props.search, () => props.debounce)
/** hint: not enough typed. loading | done | failed: a search. */
const view = computed(() => (q.value.length < props.minChars ? 'hint' : lookState.value === 'idle' ? 'loading' : lookState.value))
/** What the arrow keys walk through: the suggestions (or Retry after a failure), then always "Enter manually". */
const rows = computed(() => [
  ...(view.value === 'done' ? results.value.map((s) => ({ kind: 'hit', s })) : []),
  ...(view.value === 'failed' ? [{ kind: 'retry' }] : []),
  { kind: 'manual' },
].map((r, n) => ({ ...r, n })))
const { hi, key: navKey, scroll } = useListNav(() => rows.value.length, listEl)
const locality = (s) => [s.suburb, s.state, s.postcode].filter(Boolean).join(' ')
const labelOf = (s) => s.label || [s.line1, locality(s)].filter(Boolean).join(', ')
/** A second line for labels that are a place name rather than the address itself. */
const subOf = (s) => (s.suburb && labelOf(s).toLowerCase().includes(String(s.suburb).toLowerCase()) ? '' : [s.line1, locality(s)].filter(Boolean).join(', '))
function refresh() { if (q.value.length < props.minChars) reset(); else run(q.value) }
watch(q, () => { if (open.value) refresh() })
watch(rows, () => { if (open.value) { hi.value = 0; scroll(); reflow() } })
async function openMenu() {
  if (props.disabled || open.value || !props.search) return
  await show()
  refresh()
  hi.value = 0
}
watch(open, (v) => { if (!v) reset() })
function pick(s) {
  hide()
  text.value = ''
  touched.clear(); showAll.value = false
  commit({ ...addr.value, line1: String(s.line1 ?? ''), line2: String(s.line2 ?? ''), suburb: String(s.suburb ?? ''), state: stateCode(s.state), postcode: String(s.postcode ?? ''), country: s.country || blank().country })
  if (!props.compact) expanded.value = true
  status.value = `Address filled: ${labelOf(s)}`
  emit('pick', s)
  if (props.compact && !expanded.value) later(() => root.value?.querySelector('[data-edit]')?.focus())
}
function choose(row) {
  if (!row) return
  if (row.kind === 'hit') pick(row.s)
  else if (row.kind === 'retry') retry()
  else manual()
}
function onInput(e) { text.value = e.target.value; if (!open.value) openMenu() }
function onKey(e) {
  if (e.isComposing || props.disabled) return
  if (!open.value) { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); openMenu() } return }
  if (navKey(e)) return
  if (e.key === 'Enter') { e.preventDefault(); choose(rows.value[hi.value]) }
  else if (e.key === 'Tab') hide()
}
// The panel never takes focus (its mousedown is cancelled), so the input losing focus means the user has left: drop the half-typed search.
function onBlur() { if (open.value) hide(); text.value = '' }
function onShellDown(e) { if (props.disabled) return; if (e.target !== input.value) { e.preventDefault(); input.value?.focus() } }
const rest = ({ class: _c, style: _s, ...a }) => a
const ROW = 'flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13.5px]'
const LINK = 'rounded font-semibold text-brand-700 hover:underline focus-visible:focus-ring disabled:cursor-not-allowed disabled:opacity-60'
const RED = 'border-red-300 dark:border-red-500/40'
</script>
<template>
  <div ref="root" :class="['@container relative min-w-0', $attrs.class]" :style="[width && { width }, $attrs.style]" data-address>
    <!-- compact: the filled address on one line -->
    <template v-if="collapsed">
      <div :class="[INPUT_SHELL, shellSize(size), error || problems.length ? RED : 'border-line-strong', disabled && '!bg-surface-2 !shadow-none']" data-summary>
        <Icon name="map-pin" />
        <span class="min-w-0 flex-1 truncate" :title="line">{{ line }}</span>
        <button v-if="!disabled" type="button" data-edit :class="[LINK, 'shrink-0 px-1.5 py-0.5 text-[12.5px]']" :aria-label="`Edit address: ${line}`" @click="edit">Edit</button>
      </div>
      <p v-if="problems.length" class="mt-1.5 text-[12.5px] text-red-700 dark:text-red-300">{{ problems[0].message }}</p>
    </template>
    <template v-else>
      <div v-if="search && !(disabled && filled)" ref="trigger" @mousedown="onShellDown"
        :class="[INPUT_SHELL, shellSize(size), 'cursor-text', open ? 'border-brand-500 focus-ring' : error ? RED : 'border-line-strong', disabled && '!cursor-not-allowed !bg-surface-2 !shadow-none']">
        <Icon name="search" :class="open && '!text-brand-600'" />
        <input ref="input" v-bind="rest($attrs)" :id="$attrs.id || `${uid}-search`" :value="text" type="text" role="combobox" aria-autocomplete="list" aria-haspopup="listbox"
          :aria-expanded="open" :aria-controls="open ? `${uid}-list` : undefined" :aria-activedescendant="open ? `${uid}-${hi}` : undefined" :aria-invalid="error || undefined"
          :aria-label="$attrs['aria-label'] || 'Search for an address'" :placeholder="placeholder" :disabled="disabled" autocomplete="off" autocapitalize="off" spellcheck="false"
          class="min-w-0 flex-1 truncate bg-transparent outline-none placeholder:text-ink-4 disabled:cursor-not-allowed"
          @input="onInput" @keydown="onKey" @blur="onBlur" />
        <span v-if="open && view === 'loading'" class="grid size-4 shrink-0 place-items-center [&_svg]:!text-brand-500" data-busy><Spinner size="sm" /></span>
      </div>
      <p v-if="!expanded" class="mt-1.5 text-[12.5px] text-ink-3">
        <template v-if="search">Not listed? </template><button type="button" data-manual :class="LINK" :disabled="disabled" @click="manual">Enter manually</button>
      </p>
      <div v-if="expanded" :class="['grid grid-cols-2 gap-x-3 gap-y-3 @md:grid-cols-4', search && !(disabled && filled) && 'mt-3']" data-fields>
        <div v-for="f in fields" :key="f.key" :class="['min-w-0', f.span]">
          <label :for="`${uid}-${f.key}`" class="mb-1.5 flex items-center gap-1.5 text-[13px] font-semibold text-ink-2">
            <span class="truncate">{{ f.label }}</span><span v-if="f.req" class="text-red-600 dark:text-red-400" aria-hidden="true">*</span><span v-if="f.opt" class="font-medium text-ink-4">Optional</span>
          </label>
          <div :class="[INPUT_SHELL, shellSize(size), 'relative', shown(f.key) ? RED : 'border-line-strong', disabled && '!bg-surface-2 text-ink-3 !shadow-none']">
            <SelectMenu v-if="f.options" :id="`${uid}-${f.key}`" :data-field="f.key" :model-value="f.options.includes(addr?.[f.key]) ? addr[f.key] : ''" :disabled="disabled"
              :options="f.empty ? [{ value: '', label: f.empty }, ...f.options] : f.options" :placeholder="f.empty || 'Select'" variant="bare" caret="chevrons-up-down"
              :aria-required="f.req || undefined" :aria-invalid="!!shown(f.key) || undefined" :aria-describedby="shown(f.key) ? `${uid}-${f.key}-err` : undefined"
              class="min-w-0 flex-1 self-stretch" @change="(v) => set(f.key, v)" @blur="touched.add(f.key)" />
            <input v-else :id="`${uid}-${f.key}`" :data-field="f.key" type="text" :value="addr?.[f.key] ?? ''" :placeholder="f.placeholder" :disabled="disabled" :autocomplete="f.auto"
              :inputmode="f.numeric ? 'numeric' : undefined" :maxlength="f.max" :aria-required="f.req || undefined" :aria-invalid="!!shown(f.key) || undefined" :aria-describedby="shown(f.key) ? `${uid}-${f.key}-err` : undefined"
              :class="['min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4 disabled:cursor-not-allowed', f.numeric && 'num']"
              @input="set(f.key, $event.target.value)" @blur="touched.add(f.key)" />
          </div>
          <p v-if="shown(f.key)" :id="`${uid}-${f.key}-err`" class="mt-1.5 text-[12.5px] text-red-700 dark:text-red-300" data-problem>{{ shown(f.key) }}</p>
        </div>
      </div>
      <div v-if="expanded && !disabled && (compact || search)" class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-[12.5px]">
        <button v-if="search" type="button" data-clear :class="[LINK, '!text-ink-3 hover:!text-ink']" @click="clear">Clear address</button>
        <span class="flex-1" />
        <Btn v-if="compact" size="sm" variant="soft" icon="check" data-done @click="done">Done</Btn>
      </div>
    </template>
    <span class="sr-only" aria-live="polite">{{ status }}</span>
    <Teleport to="body">
      <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none">
        <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" data-address-panel @mousedown.prevent>
          <div ref="listEl" class="max-h-64 overflow-y-auto overscroll-contain p-1.5">
            <div v-if="view === 'loading'" class="px-2.5 py-2.5" data-state="loading"><Spinner size="sm" label="Searching addresses..." /></div>
            <div v-else-if="view === 'hint'" data-state="hint" class="px-2.5 py-2.5 text-[13px] text-ink-3">Type {{ minChars }} or more characters to search</div>
            <div v-else-if="view === 'done' && !results.length" data-state="empty" class="px-2.5 py-2.5 text-[13px] text-ink-3">No addresses match "<b class="font-semibold text-ink [overflow-wrap:anywhere]">{{ q }}</b>"</div>
            <div :id="`${uid}-list`" role="listbox" aria-label="Addresses" :aria-owns="`${uid}-${rows.length - 1}`">
              <template v-for="row in rows.slice(0, -1)" :key="row.n">
                <div v-if="row.kind === 'hit'" :id="`${uid}-${row.n}`" role="option" :aria-selected="row.n === hi" :data-hi="row.n === hi" data-hit
                  :class="[ROW, 'text-ink-2', row.n === hi && 'bg-surface-3']" @mousemove="hi = row.n" @click="choose(row)">
                  <Icon name="map-pin" class="!size-4 shrink-0 text-ink-4" />
                  <span class="min-w-0 flex-1"><span class="block truncate font-medium text-ink">{{ labelOf(row.s) }}</span><span v-if="subOf(row.s)" class="block truncate text-xs text-ink-3">{{ subOf(row.s) }}</span></span>
                </div>
                <div v-else-if="row.kind === 'retry'" :id="`${uid}-${row.n}`" role="option" :aria-selected="row.n === hi" :data-hi="row.n === hi" data-state="failed"
                  :class="[ROW, 'font-medium text-red-700 dark:text-red-300 [&_svg]:size-4', row.n === hi && 'bg-red-50 dark:bg-red-500/15']" @mousemove="hi = row.n" @click="choose(row)">
                  <Icon name="alert-circle" /><span class="min-w-0 flex-1">Could not load addresses.</span><span class="flex items-center gap-1 font-semibold"><Icon name="refresh" class="!size-3.5" />Retry</span>
                </div>
              </template>
            </div>
          </div>
          <!-- Always in reach, however long the list: the last row sits under the scroll area. -->
          <div class="border-t border-line p-1.5">
            <div :id="`${uid}-${rows.length - 1}`" role="option" :aria-selected="hi === rows.length - 1" :data-hi="hi === rows.length - 1" data-manual-row
              :class="[ROW, 'font-medium text-brand-700 [&_svg]:size-4', hi === rows.length - 1 && 'bg-brand-50']" @mousemove="hi = rows.length - 1" @click="manual">
              <Icon name="edit" /><span class="min-w-0 flex-1 truncate">Enter manually</span>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>
