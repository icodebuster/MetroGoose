<script setup>
/**
 * Advanced filter: rows of field, operator and value, joined by "match all" or "match any".
 * <FilterBuilder v-model="filter" :fields="[{ key: 'stage', label: 'Stage', type: 'select', options: STAGES }, { key: 'value', label: 'Value', type: 'money' }]" @apply="run" />
 * v-model: { match: 'all' | 'any', rules: [{ field, op, value }] }. It is never changed in place: every edit emits a new object.
 * fields: [{ key, label, type: 'text' | 'number' | 'money' | 'date' | 'select' | 'boolean', options?, get? }]. options: strings or { label, value }.
 *   The operators offered follow the type: contains / is / is not / starts with for text; =, ≠, >, <, between for numbers and money;
 *   is / before / after / between / in the last N days for dates; is / is any of for a select. All but boolean also have "is empty".
 *   Values are stored as the kit inputs give them: text, a Number, an ISO date, an option value, an array for "any of" and "between".
 * A row with no value yet is marked Incomplete and left out: of `apply`, of the summary line, and of matchesFilter().
 * The test lives in a plain file beside this one, so a list can filter without the component:
 *   import { matchesFilter, cleanFilter, describeFilter } from '@/components/ui/filterRules'
 *   leads.filter((lead) => matchesFilter(lead, filter, FIELDS))
 * groups: adds "Add group", one level deep. A group is a rule shaped { match, rules } with its own all / any.
 * compact: small inputs, stacked rows and no frame, for a popover. Rows also stack by themselves whenever the builder's box is narrow.
 * apply-label: the Apply button's text, or false to hide it when the list filters as you go. summary: false hides the sentence.
 * max-rules (default 12), add-label, empty-text, label (accessible name).
 * Emits `apply` with only the complete rules, and `clear` after Clear all has emptied the filter.
 * Slots: #actions="{ filter, count }" for buttons before Apply (Save view). Exposes add(), clear(), apply() and `result` (the complete rules).
 */
import { computed, nextTick, ref, shallowRef, toRaw, watch } from 'vue'
import Badge from './Badge.vue'
import Btn from './Btn.vue'
import DateInput from './DateInput.vue'
import DateRangeInput from './DateRangeInput.vue'
import Icon from './Icon.vue'
import MoneyInput from './MoneyInput.vue'
import NumberInput from './NumberInput.vue'
import Segmented from './Segmented.vue'
import SelectInput from './SelectInput.vue'
import Switch from './Switch.vue'
import TagSelect from './TagSelect.vue'
import TextInput from './TextInput.vue'
import { cleanFilter, convertValue, countRules, describeFilter, describeRule, emptyValue, fieldOf, inputFor, isComplete, isGroup, newRule, operatorsFor } from './filterRules'
const props = defineProps({
  fields: { type: Array, required: true },
  groups: Boolean,
  compact: Boolean,
  summary: { type: Boolean, default: true },
  applyLabel: { type: [String, Boolean], default: 'Apply filter' },
  addLabel: { type: String, default: 'Add filter' },
  emptyText: { type: String, default: 'No filters yet. Everything is shown.' },
  maxRules: { type: Number, default: 12 },
  label: { type: String, default: 'Filter' },
})
const model = defineModel({ type: Object, default: () => ({ match: 'all', rules: [] }) })
const emit = defineEmits(['apply', 'clear'])
const root = ref(null)

/* ---- state: a local copy drives the rows, because the parent's value only arrives with its next render ---- */
const tidy = (m) => { const r = toRaw(m) || {}; return { match: r.match === 'any' ? 'any' : 'all', rules: Array.isArray(r.rules) ? toRaw(r.rules) : [] } }
const state = shallowRef(tidy(model.value))
let snap = JSON.stringify(state.value)
// A value from outside (a saved view, a reset) replaces the rows; our own edit coming back round is the same text and is ignored.
watch(model, (v) => { const next = tidy(v), s = JSON.stringify(next); if (s !== snap) { snap = s; state.value = next } }, { deep: true })
function commit(next) { state.value = next; snap = JSON.stringify(next); model.value = next }

// Rules carry no id, so each object is given one here and an edited copy inherits it: a row keeps its inputs (and its focus) while typing.
const IDS = new WeakMap()
let seq = 0
const idOf = (node) => { let id = IDS.get(node); if (!id) IDS.set(node, (id = ++seq)); return id }
const keep = (from, to) => { IDS.set(to, idOf(from)); return to }

/* ---- what is drawn: one flat list, so a rule row is written once whether it stands alone or sits in a group ---- */
const fieldOptions = computed(() => props.fields.map((f) => ({ label: String(f.label ?? f.key), value: f.key })))
const items = computed(() => {
  const s = state.value, out = []
  let n = 0
  const row = (rule, path, conn, depth) => {
    const field = fieldOf(props.fields, rule.field)
    return {
      kind: 'rule', id: 'r' + idOf(rule), n: ++n, path, conn, depth, rule, field,
      ops: field ? operatorsFor(field).map((o) => ({ label: o.label, value: o.key })) : [],
      input: field ? inputFor(field, rule.op) : 'none',
      complete: isComplete(rule, props.fields),
      name: String(field?.label ?? 'Filter'),
    }
  }
  s.rules.forEach((r, i) => {
    const conn = i === 0 ? 'Where' : s.match === 'any' ? 'or' : 'and'
    if (!isGroup(r)) { out.push(row(r, [i], conn, 0)); return }
    out.push({ kind: 'group', id: 'g' + idOf(r), path: [i], conn, group: r })
    r.rules.forEach((c, j) => out.push(row(c, [i, j], j === 0 ? '' : r.match === 'any' ? 'or' : 'and', 1)))
    out.push({ kind: 'group-end', id: 'e' + idOf(r), path: [i], group: r })
  })
  return out
})
const result = computed(() => cleanFilter(state.value, props.fields))
const total = computed(() => countRules(state.value))
const pending = computed(() => total.value - countRules(result.value))
const full = computed(() => total.value >= props.maxRules)
const sentence = computed(() => describeFilter(state.value, props.fields, { none: 'Nothing is filtered yet' }))
// In a popover the panel is placed once, when it opens. A row added later can push Apply off the screen, so when the
// number of rows changes say "resize": anchored panels listen for that and place themselves again.
watch(() => items.value.length, () => { if (props.compact) nextTick(() => window.dispatchEvent(new Event('resize'))) })

/* ---- edits: each one builds a new filter from the local copy ---- */
/** Replace the node at `path` with what fn returns: a node, several nodes, or nothing to take it out. An emptied group goes too. */
function patch(path, fn) {
  const s = state.value
  const swap = (list, i, f) => { const out = list.slice(), r = f(list[i]); out.splice(i, 1, ...(r == null ? [] : Array.isArray(r) ? r : [r])); return out }
  const rules = path.length === 1 ? swap(s.rules, path[0], fn)
    : swap(s.rules, path[0], (g) => { const kids = swap(g.rules, path[1], fn); return kids.length ? keep(g, { ...g, rules: kids }) : null })
  commit({ ...s, rules })
}
function setField(it, key) {
  const field = fieldOf(props.fields, key)
  if (!field || key === it.rule.field) return
  const ops = operatorsFor(field).map((o) => o.key)
  const sameType = it.field?.type === field.type
  const op = sameType && ops.includes(it.rule.op) ? it.rule.op : ops[0]
  // A value carries over to another field of the same type, except a choice: the new field has its own options.
  const value = sameType && field.type !== 'select' ? it.rule.value : emptyValue(inputFor(field, op))
  patch(it.path, (r) => keep(r, { ...r, field: key, op, value }))
}
function setOp(it, op) {
  if (!it.field || op === it.rule.op) return
  const value = convertValue(it.rule.value, it.input, inputFor(it.field, op))
  patch(it.path, (r) => keep(r, { ...r, op, value }))
}
function setValue(it, value) {
  if (value === it.rule.value || JSON.stringify(value) === JSON.stringify(it.rule.value)) return
  patch(it.path, (r) => keep(r, { ...r, value }))
}
function setPair(it, k, v) {
  const next = Array.isArray(it.rule.value) ? it.rule.value.slice(0, 2) : [null, null]
  next[k] = v
  setValue(it, next)
}
const focusOn = (sel) => nextTick(() => root.value?.querySelector(sel)?.focus())
/** The first field no sibling uses yet, so a new row starts on something new. */
function freshField(siblings) {
  const used = new Set(siblings.filter((r) => !isGroup(r)).map((r) => r.field))
  return props.fields.find((f) => !used.has(f.key)) || props.fields[0]
}
/** Add a rule at the end, or to the group at `groupPath`. */
function add(groupPath) {
  if (full.value || !props.fields.length) return
  const s = state.value, gi = Array.isArray(groupPath) ? groupPath[0] : -1
  const group = gi >= 0 && isGroup(s.rules[gi]) ? s.rules[gi] : null
  const rule = newRule(freshField(group ? group.rules : s.rules))
  commit({ ...s, rules: group ? s.rules.map((r, i) => (i === gi ? keep(r, { ...r, rules: [...r.rules, rule] }) : r)) : [...s.rules, rule] })
  focusOn(`[data-row="r${idOf(rule)}"] [data-field]`)
}
function addGroup() {
  if (full.value || !props.fields.length) return
  const s = state.value, rule = newRule(props.fields[0])
  // A group usually says the opposite of the filter around it: "all of these, and any of those".
  commit({ ...s, rules: [...s.rules, { match: s.match === 'any' ? 'all' : 'any', rules: [rule] }] })
  focusOn(`[data-row="r${idOf(rule)}"] [data-field]`)
}
function duplicate(it) {
  if (full.value) return
  const copy = { ...it.rule, value: Array.isArray(it.rule.value) ? it.rule.value.slice() : it.rule.value }
  patch(it.path, (r) => [r, copy])
  focusOn(`[data-row="r${idOf(copy)}"] [data-field]`)
}
function remove(it) {
  const at = items.value.filter((x) => x.kind === 'rule').findIndex((x) => x.id === it.id)
  patch(it.path, () => null)
  // Focus stays in the list: the row that moved up, else the one before, else the Add button.
  nextTick(() => { const b = root.value?.querySelectorAll('[data-remove]') || []; (b[at] || b[at - 1] || root.value?.querySelector('[data-add]'))?.focus() })
}
function removeGroup(it) { patch(it.path, () => null); focusOn('[data-add]') }
function setMatch(m) { if (m !== state.value.match) commit({ ...state.value, match: m === 'any' ? 'any' : 'all' }) }
function setGroupMatch(it, m) { if (m !== it.group.match) patch(it.path, (g) => keep(g, { ...g, match: m === 'any' ? 'any' : 'all' })) }
function clear() { commit({ match: 'all', rules: [] }); emit('clear'); focusOn('[data-add]') }
function apply() { emit('apply', result.value) }
defineExpose({ add, clear, apply, result })

/* ---- options for the choice controls ---- */
const optList = (field) => (field?.options || []).map((o) => (o && typeof o === 'object' ? { label: String(o.label ?? o.value), value: o.value ?? o.label } : { label: String(o), value: o }))
// TagSelect works in labels; the rule stores option values.
const tagLabels = (it) => { const o = optList(it.field); return (Array.isArray(it.rule.value) ? it.rule.value : []).map((v) => o.find((x) => String(x.value) === String(v))?.label ?? String(v)) }
const setTags = (it, labels) => { const o = optList(it.field); setValue(it, labels.map((l) => { const hit = o.find((x) => x.label === l); return hit ? hit.value : l })) }
const pairAt = (it, k) => (Array.isArray(it.rule.value) && typeof it.rule.value[k] === 'number' ? it.rule.value[k] : null)

const MATCH = [{ key: 'all', label: 'All' }, { key: 'any', label: 'Any' }]
const size = computed(() => (props.compact ? 'sm' : undefined))
const line = computed(() => (props.compact ? 'min-h-8' : 'min-h-[38px]'))
// Rows sit on one line when the builder's own box is wide (a container query) and stack when it is narrow, or always with `compact`.
const CONN = 'pb-1 text-[11.5px] font-semibold uppercase tracking-[0.04em] text-ink-4'
const WIDE = {
  li: 'flex flex-col @2xl:flex-row @2xl:items-start @2xl:gap-2',
  conn: CONN + ' @2xl:w-[52px] @2xl:shrink-0 @2xl:pb-0 @2xl:pt-[9px] @2xl:text-right @2xl:text-[12.5px] @2xl:font-medium @2xl:normal-case @2xl:tracking-normal @2xl:text-ink-3',
  inner: CONN + ' @2xl:w-7 @2xl:shrink-0 @2xl:pb-0 @2xl:pt-[9px] @2xl:text-[12.5px] @2xl:font-medium @2xl:normal-case @2xl:tracking-normal @2xl:text-ink-3',
  spacer: 'hidden @2xl:block @2xl:w-[52px] @2xl:shrink-0',
  body: 'flex min-w-0 flex-1 flex-col @2xl:flex-row @2xl:items-start @2xl:gap-2',
  grid: 'grid min-w-0 flex-1 grid-cols-2 items-start gap-2 @2xl:grid-cols-[minmax(0,5fr)_minmax(0,4fr)_minmax(0,9fr)]',
  value: 'col-span-2 @2xl:col-span-1',
}
const STACK = { li: 'flex flex-col', conn: CONN, inner: CONN, spacer: 'hidden', body: 'flex min-w-0 flex-1 flex-col', grid: 'grid min-w-0 flex-1 grid-cols-2 items-start gap-2', value: 'col-span-2' }
const L = computed(() => (props.compact ? STACK : WIDE))
const BOX = 'border-line bg-surface-2' // the frame a group draws round its rows
</script>
<template>
  <section ref="root" role="group" :aria-label="label" :class="['@container min-w-0 text-[13.5px] text-ink-2', !compact && 'overflow-hidden rounded-[10px] border border-line bg-surface']">
    <div v-if="total > 1" role="group" aria-label="How the filters combine" :class="['flex flex-wrap items-center gap-2 text-[13px] text-ink-3', compact ? 'pb-1.5' : 'px-3 pt-3']">
      <span>Match</span>
      <Segmented size="sm" :items="MATCH" :model-value="state.match" @update:model-value="setMatch" />
      <span>of these filters</span>
    </div>

    <ul v-if="items.length" :class="['flex flex-col', compact ? 'py-1' : 'px-3 py-2']">
      <template v-for="it in items" :key="it.id">
        <li v-if="it.kind === 'rule'" :data-row="it.id" :data-incomplete="!it.complete || undefined" :class="[L.li, it.depth ? '' : 'py-1']">
          <span v-if="!it.depth" :class="L.conn">{{ it.conn }}</span>
          <span v-else :class="L.spacer" />
          <div role="group" :aria-label="`Filter ${it.n}${it.complete ? ': ' + describeRule(it.rule, fields) : ', incomplete'}`" :class="[L.body, it.depth && ['border-x px-2.5 py-1', BOX]]">
            <span v-if="it.depth" :class="[L.inner, !it.conn && '@max-2xl:hidden']">{{ it.conn }}</span>
            <div :class="L.grid">
              <SelectInput data-field :size="size" :options="fieldOptions" :model-value="it.rule.field" placeholder="Choose a field" search-placeholder="Search fields..."
                :aria-label="`Field, filter ${it.n}: ${it.field ? it.name : 'not chosen'}`" @update:model-value="(v) => setField(it, v)" />
              <SelectInput v-if="it.ops.length > 1" data-op :size="size" :options="it.ops" :model-value="it.rule.op"
                :aria-label="`Condition, filter ${it.n}: ${it.ops.find((o) => o.value === it.rule.op)?.label || 'not chosen'}`" @update:model-value="(v) => setOp(it, v)" />
              <span v-else :class="['flex items-center px-3 text-ink-3', line]">{{ it.ops[0]?.label || '' }}</span>

              <div :class="['flex min-w-0 items-start gap-1.5', L.value]">
                <div :key="`${it.rule.field}:${it.rule.op}`" class="flex min-w-0 flex-1 flex-wrap items-center gap-2">
                  <label v-if="it.input === 'text'" class="relative block min-w-0 flex-1">
                    <span class="sr-only">{{ it.name }}, text to look for</span>
                    <TextInput :size="size" :model-value="it.rule.value ?? ''" placeholder="Text to look for" @update:model-value="(v) => setValue(it, v)" />
                  </label>
                  <NumberInput v-else-if="it.input === 'number'" class="min-w-0 flex-1" :size="size" :model-value="typeof it.rule.value === 'number' ? it.rule.value : null" placeholder="0"
                    :aria-label="`${it.name}, number`" @update:model-value="(v) => setValue(it, v)" />
                  <MoneyInput v-else-if="it.input === 'money'" class="flex-1" :size="size" :precision="it.field.precision ?? 0" :model-value="typeof it.rule.value === 'number' ? it.rule.value : null"
                    :aria-label="`${it.name}, amount`" @update:model-value="(v) => setValue(it, v)" />
                  <template v-else-if="it.input === 'numberpair'">
                    <NumberInput class="min-w-[104px] flex-1" :size="size" :model-value="pairAt(it, 0)" placeholder="0" :aria-label="`${it.name}, from`" @update:model-value="(v) => setPair(it, 0, v)" />
                    <span class="text-ink-3">and</span>
                    <NumberInput class="min-w-[104px] flex-1" :size="size" :model-value="pairAt(it, 1)" placeholder="0" :aria-label="`${it.name}, to`" @update:model-value="(v) => setPair(it, 1, v)" />
                  </template>
                  <template v-else-if="it.input === 'moneypair'">
                    <MoneyInput class="min-w-[104px] flex-1" :size="size" :precision="it.field.precision ?? 0" :model-value="pairAt(it, 0)" :aria-label="`${it.name}, from`" @update:model-value="(v) => setPair(it, 0, v)" />
                    <span class="text-ink-3">and</span>
                    <MoneyInput class="min-w-[104px] flex-1" :size="size" :precision="it.field.precision ?? 0" :model-value="pairAt(it, 1)" :aria-label="`${it.name}, to`" @update:model-value="(v) => setPair(it, 1, v)" />
                  </template>
                  <label v-else-if="it.input === 'date'" class="relative block min-w-0 flex-1">
                    <span class="sr-only">{{ it.name }}, date</span>
                    <DateInput :size="size" :model-value="it.rule.value || ''" placeholder="Pick a date" @update:model-value="(v) => setValue(it, v)" />
                  </label>
                  <DateRangeInput v-else-if="it.input === 'daterange'" class="min-w-0 flex-1" :size="size" :model-value="Array.isArray(it.rule.value) ? it.rule.value : null" placeholder="First and last day"
                    :aria-label="`${it.name}, first and last day`" @update:model-value="(v) => setValue(it, v)" />
                  <NumberInput v-else-if="it.input === 'days'" class="max-w-[200px] flex-1" :size="size" :min="1" :max="3650" suffix="days" :model-value="typeof it.rule.value === 'number' ? it.rule.value : null"
                    :aria-label="`${it.name}, number of days`" @update:model-value="(v) => setValue(it, v)" />
                  <SelectInput v-else-if="it.input === 'option'" class="min-w-0 flex-1" :size="size" :options="optList(it.field)" :model-value="it.rule.value ?? ''" placeholder="Choose..."
                    :aria-label="`${it.name}, value: ${it.rule.value === '' || it.rule.value == null ? 'not chosen' : it.rule.value}`" @update:model-value="(v) => setValue(it, v)" />
                  <TagSelect v-else-if="it.input === 'options'" role="group" class="min-w-0 flex-1" :items="tagLabels(it)" :options="optList(it.field).map((o) => o.label)" placeholder="Choose one or more..."
                    :aria-label="`${it.name}, values`" @update:items="(v) => setTags(it, [...v])" />
                  <label v-else-if="it.input === 'bool'" :class="['flex items-center gap-2 px-1 text-ink-2', line]">
                    <Switch :model-value="it.rule.value === true" :aria-label="`${it.name}`" @update:model-value="(v) => setValue(it, !!v)" />{{ it.rule.value ? 'Yes' : 'No' }}
                  </label>
                  <span v-else-if="it.field" :class="['flex items-center px-1 text-[13px] text-ink-4', line]">No value needed</span>
                </div>
                <span :class="['flex shrink-0 items-center gap-0.5', line]">
                  <Badge v-if="!it.complete" tone="amber" icon="alert-triangle" class="mr-1" title="Not used until it has a value">Incomplete</Badge>
                  <Btn variant="ghost" size="sm" icon="copy" :title="`Duplicate filter ${it.n}`" :disabled="full" @click="duplicate(it)" />
                  <Btn data-remove variant="ghost" size="sm" icon="x" :title="`Remove filter ${it.n}`" @click="remove(it)" />
                </span>
              </div>
            </div>
          </div>
        </li>

        <li v-else-if="it.kind === 'group'" :class="[L.li, 'pt-1']">
          <span :class="L.conn">{{ it.conn }}</span>
          <div role="group" aria-label="How this group combines" :class="['flex min-w-0 flex-1 flex-wrap items-center gap-2 rounded-t-lg border border-b-0 py-1.5 pl-2.5 pr-1 text-[13px] text-ink-3', BOX]">
            <Segmented size="sm" :items="MATCH" :model-value="it.group.match" @update:model-value="(m) => setGroupMatch(it, m)" />
            <span class="min-w-0 flex-1">of this group</span>
            <Btn variant="ghost" size="sm" icon="x" title="Remove group" @click="removeGroup(it)" />
          </div>
        </li>

        <li v-else :class="[L.li, 'pb-1']">
          <span :class="L.spacer" />
          <div :class="['min-w-0 flex-1 rounded-b-lg border border-t-0 px-1 pb-1', BOX]">
            <Btn variant="ghost" size="sm" icon="plus" :disabled="full" @click="add(it.path)">Add to group</Btn>
          </div>
        </li>
      </template>
    </ul>
    <p v-else :class="['text-[13px] text-ink-4', compact ? 'py-2' : 'px-3 py-5 text-center']">{{ emptyText }}</p>

    <p v-if="summary && items.length" data-summary aria-live="polite" :class="['flex items-start gap-2 bg-surface-2 text-[13px] leading-5 text-ink-2', compact ? 'mt-1 rounded-lg px-2.5 py-2' : 'border-t border-line px-3 py-2.5']">
      <Icon name="filter" class="mt-[3px] !size-3.5 shrink-0 text-ink-4" />
      <span class="min-w-0">{{ sentence }}<span v-if="pending" class="text-amber-700 dark:text-amber-300"> · {{ pending }} incomplete {{ pending === 1 ? 'row is' : 'rows are' }} left out</span></span>
    </p>

    <div :class="['flex flex-wrap items-center gap-x-1 gap-y-2', compact ? 'pt-2' : 'border-t border-line px-2 py-2']">
      <Btn data-add variant="ghost" size="sm" icon="plus" :disabled="full" @click="add()">{{ addLabel }}</Btn>
      <Btn v-if="groups" variant="ghost" size="sm" icon="layers" :disabled="full" @click="addGroup">Add group</Btn>
      <span v-if="full" class="px-1 text-[12.5px] text-ink-3">{{ maxRules }} is the most</span>
      <span class="flex-1" />
      <slot name="actions" :filter="result" :count="total - pending" />
      <Btn v-if="items.length" variant="ghost" size="sm" @click="clear">Clear all</Btn>
      <Btn v-if="applyLabel" variant="primary" size="sm" @click="apply">{{ applyLabel === true ? 'Apply filter' : applyLabel }}</Btn>
    </div>
  </section>
</template>
