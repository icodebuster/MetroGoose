<script setup>
/**
 * Merge duplicate records: two (or three) records side by side, the user picks which value wins for each field.
 * <MergeTable v-model="choices" v-model:hide-same="hideSame" :records="[a, b]" :titles="[a.name, b.name]"
 *   :fields="[{ key: 'phone', label: 'Phone' }, { key: 'revenue', label: 'Revenue', format: (v) => money(v) }]">
 *   <template #footer="{ merged, conflicts }"><Btn variant="primary" @click="save(merged)">Merge {{ conflicts }} fields</Btn></template>
 * </MergeTable>
 * v-model: { fieldKey: recordIndex }. A field without a choice takes the first record that has a value, so {} already gives a full result.
 * format(value, record) turns a raw value into text. Fields whose values are equal are marked Same and need no choice;
 * hide-same (v-model:hide-same, with a switch above the table) leaves them out. An empty value shows a dash and cannot be picked
 * while another record has a value, unless allow-empty. readonly shows the outcome without controls.
 * Each choice is a radio: Tab reaches the picked one, the arrow keys move along the row. "Use all" in a heading takes every value that record has.
 * Slots: #value="{ field, record, value, index, text }" for rich cells (text is the formatted value, for the fields you leave alone),
 * #heading="{ record, index, title }" for the column heading,
 * #footer="{ merged, conflicts, choices }": merged holds the listed fields only, conflicts is how many fields differ.
 * Emits change { key, index } for one pick and use-all { index } for the heading button. It sits on a surface (a Card or a modal) and scrolls sideways when narrow.
 */
import { computed } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import Radio from './Radio.vue'
import Switch from './Switch.vue'
const props = defineProps({
  fields: { type: Array, required: true },
  records: { type: Array, required: true },
  titles: { type: Array, default: () => [] },
  readonly: Boolean,
  allowEmpty: Boolean,
  fieldLabel: { type: String, default: 'Field' },
  resultLabel: { type: String, default: 'Result' },
  label: { type: String, default: 'Choose the values to keep' },
})
const model = defineModel({ type: Object, default: () => ({}) })
const hide = defineModel('hideSame', { type: Boolean, default: false })
const emit = defineEmits(['change', 'use-all'])

const n = computed(() => props.records.length)
const title = (i) => props.titles[i] ?? `Record ${i + 1}`
const raw = (f, i) => props.records[i]?.[f.key]
const isEmpty = (v) => v == null || (typeof v === 'string' && !v.trim()) || (Array.isArray(v) && !v.length)
const norm = (v) => (isEmpty(v) ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v).trim())
/** The value as text: what a cell shows without the #value slot, and what a screen reader hears. */
function text(f, i) {
  const v = raw(f, i)
  if (isEmpty(v)) return ''
  return String((f.format ? f.format(v, props.records[i]) : Array.isArray(v) ? v.join(', ') : v) ?? '')
}
const canPick = (f, i) => props.allowEmpty || !isEmpty(raw(f, i))
function winner(f) {
  const m = model.value?.[f.key]
  if (Number.isInteger(m) && m >= 0 && m < n.value && canPick(f, m)) return m
  return Math.max(0, props.records.findIndex((_, i) => !isEmpty(raw(f, i))))
}
const rows = computed(() => props.fields.map((f) => {
  const same = props.records.every((_, i) => norm(raw(f, i)) === norm(raw(f, 0)))
  return { f, key: f.key, label: f.label ?? f.key, same, win: same ? 0 : winner(f) }
}))
const differing = computed(() => rows.value.filter((r) => !r.same))
const conflicts = computed(() => differing.value.length)
const picking = computed(() => !props.readonly && conflicts.value > 0) // there is something to choose, so the headings carry "Use all"
const shown = computed(() => (hide.value ? differing.value : rows.value))
const choices = computed(() => Object.fromEntries(rows.value.map((r) => [r.key, r.win])))
const merged = computed(() => Object.fromEntries(rows.value.map((r) => [r.key, raw(r.f, r.win) ?? null])))

function pick(r, i) {
  if (props.readonly || r.same || r.win === i || !canPick(r.f, i)) return
  model.value = { ...model.value, [r.key]: i }
  emit('change', { key: r.key, index: i })
}
/** The fields record i could win: it differs there and has a value (or empty values are allowed). */
const usable = (i) => differing.value.filter((r) => canPick(r.f, i))
const usesAll = (i) => usable(i).every((r) => r.win === i)
function useAll(i) {
  const next = { ...model.value }
  for (const r of usable(i)) next[r.key] = i
  model.value = next
  emit('use-all', { index: i })
}
// Radio group keys: arrows move to the next value that can be picked in the row (wrapping) and pick it.
function onKey(e, r, i) {
  const dir = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]
  if (!dir) return
  e.preventDefault()
  for (let k = 1; k < n.value; k++) {
    const j = (((i + dir * k) % n.value) + n.value) % n.value
    if (!canPick(r.f, j)) continue
    pick(r, j)
    e.currentTarget.closest('tr')?.querySelector(`[data-rec="${j}"]`)?.focus()
    return
  }
}

const CELL = 'flex min-h-10 w-full items-center gap-2.5 rounded-lg border px-3 py-2 text-left text-[13.5px] font-medium leading-5'
const ON = 'border-brand-500 bg-brand-50 text-ink shadow-[inset_0_0_0_1px_var(--color-brand-500)]'
const OFF = 'border-line bg-surface text-ink-2 hover:border-line-strong hover:bg-surface-2 dark:hover:bg-surface-3'
const NONE = 'border-dashed border-line text-ink-4'
const TD = 'px-1 py-[3px] align-middle'
const TH = 'px-1 pb-2 text-left align-bottom text-xs font-semibold text-ink-3'
</script>
<template>
  <div class="min-w-0">
    <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-[13px] text-ink-3">
      <span v-if="conflicts" aria-live="polite"><b class="font-semibold text-ink">{{ conflicts }}</b> of {{ rows.length }} {{ rows.length === 1 ? 'field differs' : 'fields differ' }}</span>
      <span v-else aria-live="polite" class="inline-flex items-center gap-1.5"><Icon name="check-circle" class="!size-4 text-emerald-600 dark:text-emerald-400" />Every field is the same, nothing to choose</span>
      <span class="flex-1" />
      <label v-if="rows.length - conflicts" class="inline-flex items-center gap-2 font-medium text-ink-2"><Switch :model-value="hide" @update:model-value="(v) => (hide = v)" />Hide same ({{ rows.length - conflicts }})</label>
    </div>

    <!-- relative: the visually hidden labels inside are absolutely positioned, and must scroll with the table instead of widening the page -->
    <div class="relative overflow-x-auto">
      <table class="w-full table-fixed border-separate border-spacing-0" :style="{ minWidth: `${116 + (n + 1) * 176}px` }">
        <caption class="sr-only">{{ label }}</caption>
        <colgroup><col class="w-[132px] max-sm:w-[104px]" /><col v-for="i in n + 1" :key="i" /></colgroup>
        <thead>
          <tr>
            <th scope="col" :class="[TH, 'sticky left-0 z-[2] bg-surface !pl-0']"><div :class="['flex items-center', picking ? 'h-[30px]' : 'h-5']">{{ fieldLabel }}</div></th>
            <!-- Heading on top, its control underneath: every column lines up however long the title is. -->
            <th v-for="(rec, i) in records" :key="i" scope="col" :class="TH">
              <div class="text-[13.5px] leading-5 text-ink [overflow-wrap:anywhere]"><slot name="heading" :record="rec" :index="i" :title="title(i)">{{ title(i) }}</slot></div>
              <div v-if="picking" class="mt-1.5 flex h-[30px] items-center">
                <span v-if="usable(i).length && usesAll(i)" class="inline-flex items-center gap-1 text-[12.5px] text-brand-700 [&_svg]:size-3.5"><Icon name="check" />All used</span>
                <Btn v-else size="sm" :disabled="!usable(i).length" :title="usable(i).length ? `Use every value from ${title(i)}` : `${title(i)} has nothing else to offer`" :data-use-all="i" @click="useAll(i)">Use all</Btn>
              </div>
            </th>
            <th scope="col" :class="[TH, '!pr-0']"><div :class="['flex items-center', picking ? 'h-[30px]' : 'h-5']">{{ resultLabel }}</div></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in shown" :key="r.key" :data-field="r.key">
            <th scope="row" :class="[TD, 'sticky left-0 z-[1] bg-surface !pl-0 pr-2 text-left text-[13px] font-medium text-ink-3 [overflow-wrap:anywhere]']">{{ r.label }}</th>
            <td v-if="r.same" :colspan="n" :class="TD">
              <div :class="[CELL, 'border-line bg-surface-2 text-ink-2']">
                <Icon name="check" class="!size-4 text-ink-4" />
                <span class="min-w-0 flex-1 [overflow-wrap:anywhere]">
                  <slot v-if="text(r.f, 0)" name="value" :field="r.f" :record="records[0]" :value="raw(r.f, 0)" :index="0" :text="text(r.f, 0)">{{ text(r.f, 0) }}</slot>
                  <template v-else><span class="font-normal text-ink-4" aria-hidden="true">–</span><span class="sr-only">Empty</span></template>
                </span>
                <span class="shrink-0 text-xs font-normal text-ink-3">Same</span>
              </div>
            </td>
            <template v-else>
              <td v-for="(rec, i) in records" :key="i" :class="TD">
                <component :is="readonly ? 'div' : 'button'" :type="readonly ? undefined : 'button'" :role="readonly ? undefined : 'radio'" :aria-checked="readonly ? undefined : r.win === i"
                  :disabled="readonly ? undefined : !canPick(r.f, i)" :tabindex="readonly ? undefined : r.win === i ? 0 : -1" :data-rec="i" :data-on="r.win === i"
                  :aria-label="readonly ? undefined : `${r.label}: ${text(r.f, i) || 'empty'}, from ${title(i)}`" :title="readonly || canPick(r.f, i) ? undefined : 'Empty: there is nothing to keep from this record'"
                  :class="[CELL, readonly ? (r.win === i ? 'border-brand-200 bg-brand-50 text-ink' : 'border-line text-ink-3') : ['transition-colors focus-visible:focus-ring', r.win === i ? ON : canPick(r.f, i) ? OFF : NONE]]"
                  @click="pick(r, i)" @keydown="!readonly && onKey($event, r, i)">
                  <Radio v-if="!readonly" :checked="r.win === i" :class="!canPick(r.f, i) && 'opacity-40'" />
                  <Icon v-else-if="r.win === i" name="check" class="!size-4 text-brand-600" />
                  <span v-else class="size-4 shrink-0" />
                  <span class="min-w-0 flex-1 [overflow-wrap:anywhere]">
                    <span v-if="readonly && r.win === i" class="sr-only">Kept: </span>
                    <slot v-if="text(r.f, i)" name="value" :field="r.f" :record="rec" :value="raw(r.f, i)" :index="i" :text="text(r.f, i)">{{ text(r.f, i) }}</slot>
                    <template v-else><span class="font-normal text-ink-4" aria-hidden="true">–</span><span class="sr-only">Empty</span></template>
                  </span>
                </component>
              </td>
            </template>
            <td :class="[TD, '!pr-0']" data-result>
              <div :class="[CELL, 'border-transparent bg-surface-3 text-ink']">
                <span class="min-w-0 flex-1 [overflow-wrap:anywhere]">
                  <slot v-if="text(r.f, r.win)" name="value" :field="r.f" :record="records[r.win]" :value="raw(r.f, r.win)" :index="r.win" :text="text(r.f, r.win)">{{ text(r.f, r.win) }}</slot>
                  <template v-else><span class="font-normal text-ink-4" aria-hidden="true">–</span><span class="sr-only">Empty</span></template>
                </span>
              </div>
            </td>
          </tr>
          <tr v-if="!shown.length">
            <td :colspan="n + 2" class="py-6 text-center text-[13px] text-ink-3">{{ rows.length ? `All ${rows.length} fields are the same and hidden.` : 'No fields to compare.' }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="$slots.footer" class="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4"><slot name="footer" :merged="merged" :conflicts="conflicts" :choices="choices" /></div>
  </div>
</template>
