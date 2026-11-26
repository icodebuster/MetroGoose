<script setup>
/**
 * Shows what changed between two versions, as a table of fields or as a line by line text diff.
 * <DiffView :fields="[{ label: 'Total', before: 48200, after: 51750, format: money }, { label: 'Valid until', before: '', after: '30 Nov 2026' }]" only-changed />
 * <DiffView :before="oldTerms" :after="newTerms" layout="split" />
 * Fields mode (pass `fields`): an audit trail table, Field | Before | After. fields: [{ label, before, after, format? }]; format(value) turns a
 *   raw value into text (money, a date). A changed value is struck out in red on the left and shown in green on the right; an empty before
 *   reads "Added" and an empty after reads "Removed". only-changed hides the rows that are the same behind a "Show 6 unchanged" button.
 * Text mode (pass `before` and `after` strings): a line diff, with the words that changed highlighted inside a changed line.
 *   layout: unified (default, one column, removed lines above added ones) or split (before on the left, after on the right; it falls back
 *   to unified when the component is narrower than 640px). line-numbers (default true). Long runs of unchanged lines collapse to a
 *   "12 unchanged lines" button that opens them: context (default 3) is how many unchanged lines stay around each change, and
 *   :collapse="false" shows everything. mono uses the code font, for settings files and templates. max-height ('320px') scrolls the diff.
 *   A text too long to compare safely (past about 2,000 changed lines a side, or 400,000 characters) is shown as plain before and after.
 * summary (default true): the line above the diff, "+4 -2" for text or "3 of 9 fields changed" for fields.
 * before-label / after-label: the column headings (Before / After). label: the name read to screen readers. flush: no frame, for inside a Card.
 * Nothing relies on colour alone: removed text is a <del> with a - mark, added text is an <ins> with a + mark.
 * Emits expand { count } when a collapsed run is opened and toggle-unchanged (shown) when the unchanged fields are shown or hidden.
 */
import { computed, h, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { diffText } from './diffText'
import { tone } from '@/lib/tones'
const props = defineProps({
  fields: Array,
  onlyChanged: Boolean,
  before: { type: String, default: '' },
  after: { type: String, default: '' },
  layout: { type: String, default: 'unified' },
  lineNumbers: { type: Boolean, default: true },
  context: { type: Number, default: 3 },
  collapse: { type: Boolean, default: true },
  mono: Boolean,
  maxHeight: String,
  summary: { type: Boolean, default: true },
  beforeLabel: { type: String, default: 'Before' },
  afterLabel: { type: String, default: 'After' },
  fieldLabel: { type: String, default: 'Field' },
  label: String,
  flush: Boolean,
})
const emit = defineEmits(['expand', 'toggle-unchanged'])
const RED = tone('red'), GREEN = tone('green')
const plural = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`

/* ---- fields ---- */
const isEmpty = (v) => v == null || (typeof v === 'string' && !v.trim()) || (Array.isArray(v) && !v.length)
function fieldText(f, v) {
  if (isEmpty(v)) return ''
  const out = f.format ? f.format(v) : Array.isArray(v) ? v.join(', ') : typeof v === 'boolean' ? (v ? 'Yes' : 'No') : v
  return String(out ?? '')
}
const fieldRows = computed(() => (props.fields || []).map((f, i) => {
  const b = fieldText(f, f.before), a = fieldText(f, f.after)
  return { key: i, label: f.label ?? '', b, a, state: b === a ? 'same' : !b ? 'added' : !a ? 'removed' : 'changed' }
}))
const changedCount = computed(() => fieldRows.value.filter((r) => r.state !== 'same').length)
const sameCount = computed(() => fieldRows.value.length - changedCount.value)
const showSame = ref(false)
const shownFields = computed(() => (props.onlyChanged && !showSame.value ? fieldRows.value.filter((r) => r.state !== 'same') : fieldRows.value))
function toggleSame() { showSame.value = !showSame.value; emit('toggle-unchanged', showSame.value) }

/* ---- text ---- */
const diff = computed(() => (props.fields ? null : diffText(props.before, props.after)))
const opened = ref(new Set()) // the collapsed runs the reader has opened, by the number of their first line
watch(() => [props.before, props.after], () => { opened.value = new Set() })
// Split needs room for two columns of text: under 640px of its own width the diff is drawn unified.
const root = ref(null)
const wide = ref(true)
let ro = null
onMounted(() => {
  if (typeof ResizeObserver === 'undefined' || !root.value) return
  ro = new ResizeObserver(([e]) => { wide.value = e.contentRect.width >= 640 })
  ro.observe(root.value)
})
onBeforeUnmount(() => ro?.disconnect())
const split = computed(() => props.layout === 'split' && wide.value)

/** The blocks as table rows: same | gap | del | add for unified; same | gap | pair { del, add } for split. */
const rows = computed(() => {
  const d = diff.value
  if (!d || d.tooLong) return []
  const out = []
  const ctx = Math.max(0, props.context)
  d.blocks.forEach((blk, bi) => {
    if (blk.t === 'same') {
      const L = blk.lines
      const head = bi > 0 ? Math.min(ctx, L.length) : 0
      const tail = bi < d.blocks.length - 1 ? Math.min(ctx, L.length - head) : 0
      const hidden = L.length - head - tail
      const key = L[0].a
      // A gap is worth it from three lines up; a text with no changes at all stays open unless it is long.
      if (!props.collapse || hidden < (d.blocks.length === 1 ? 13 : 3) || opened.value.has(key)) { for (const line of L) out.push({ k: 'same', line, id: `s${line.a}` }); return }
      for (const line of L.slice(0, head)) out.push({ k: 'same', line, id: `s${line.a}` })
      out.push({ k: 'gap', key, count: hidden, id: `g${key}` })
      for (const line of L.slice(L.length - tail)) out.push({ k: 'same', line, id: `s${line.a}` })
    } else if (split.value) {
      for (let k = 0; k < Math.max(blk.del.length, blk.add.length); k++) out.push({ k: 'pair', del: blk.del[k] || null, add: blk.add[k] || null, id: `p${blk.del[k]?.a ?? ''}-${blk.add[k]?.b ?? ''}` })
    } else {
      for (const line of blk.del) out.push({ k: 'del', line, id: `d${line.a}` })
      for (const line of blk.add) out.push({ k: 'add', line, id: `a${line.b}` })
    }
  })
  return out
})
const identical = computed(() => !!diff.value && !diff.value.tooLong && !diff.value.added && !diff.value.removed)
const nothing = computed(() => identical.value && !diff.value.blocks.length)
const live = ref('')
const scroller = ref(null)
function expand(row) {
  opened.value = new Set([...opened.value, row.key])
  emit('expand', { count: row.count })
  live.value = `${plural(row.count, 'unchanged line')} shown`
  nextTick(() => scroller.value?.focus({ preventScroll: true })) // the button is gone: keep focus in the diff
}

/** One line's text. A changed line is a <del> or <ins>; when only some words changed, just those are wrapped. */
const WORD = { del: 'rounded-[3px] bg-red-200/80 line-through decoration-red-500/70 dark:bg-red-500/40 dark:decoration-red-300/70', add: 'rounded-[3px] bg-emerald-200/80 no-underline dark:bg-emerald-500/40' }
const LineText = (p) => {
  const text = p.line.text || ' '
  if (p.kind === 'same') return text
  const tag = p.kind === 'del' ? 'del' : 'ins'
  if (!p.line.parts) return h(tag, { class: 'no-underline' }, text)
  return p.line.parts.map((part) => (part.t === 'same' ? part.text : h(tag, { class: WORD[p.kind] }, part.text)))
}
LineText.props = ['line', 'kind']

const ROW = { del: RED.soft, add: GREEN.soft, same: '' }
const NUM = 'num w-px select-none whitespace-nowrap px-2 text-right align-top text-[11.5px]'
const MARK = 'w-px select-none pl-1.5 pr-1 align-top font-mono font-semibold'
const TEXT = 'whitespace-pre-wrap py-px pr-3 align-top text-ink [overflow-wrap:anywhere]'
const GAP = 'flex w-full items-center gap-2 bg-surface-2 px-3 py-1.5 text-left font-sans text-[12.5px] text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring focus-visible:relative [&_svg]:size-3.5'
const TAG = 'inline-block rounded px-1.5 py-px align-baseline text-[11px] font-semibold leading-4'
const cols = computed(() => (split.value ? (props.lineNumbers ? 6 : 4) : (props.lineNumbers ? 4 : 2)))
</script>
<template>
  <div ref="root" data-diff-view :data-mode="fields ? 'fields' : 'text'" :class="['relative min-w-0 bg-surface text-[13px] text-ink-2', !flush && 'overflow-hidden rounded-xl border border-line']">
    <!-- Fields: an audit trail table -->
    <template v-if="fields">
      <div v-if="summary" data-summary class="flex flex-wrap items-center gap-x-2 gap-y-1 border-b border-line bg-surface-2 px-3 py-2 text-[12.5px] text-ink-3" aria-live="polite">
        <template v-if="changedCount"><b class="num font-semibold text-ink">{{ changedCount }}</b> of {{ plural(fieldRows.length, 'field') }} changed</template>
        <template v-else><Icon name="check-circle" class="!size-4 text-emerald-600 dark:text-emerald-400" />{{ fieldRows.length ? 'No changes' : 'No fields to compare' }}</template>
      </div>
      <table v-if="fieldRows.length" class="w-full table-fixed border-collapse leading-5">
        <caption class="sr-only">{{ label || 'What changed' }}</caption>
        <colgroup><col class="w-[30%]" /><col class="w-[35%]" /><col class="w-[35%]" /></colgroup>
        <thead>
          <tr class="border-b border-line text-left text-xs font-semibold text-ink-3">
            <th scope="col" class="px-3 py-2 font-semibold">{{ fieldLabel }}</th>
            <th scope="col" class="px-3 py-2 font-semibold">{{ beforeLabel }}</th>
            <th scope="col" class="px-3 py-2 font-semibold">{{ afterLabel }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in shownFields" :key="r.key" :data-state="r.state" class="border-b border-line last:border-b-0">
            <th scope="row" :class="['px-3 py-2 text-left align-top font-medium [overflow-wrap:anywhere]', r.state === 'same' ? 'text-ink-3' : 'text-ink-2']">{{ r.label }}</th>
            <td :class="['px-3 py-2 align-top [overflow-wrap:anywhere]', r.state === 'same' && 'text-ink-3']">
              <template v-if="r.state === 'same' || r.state === 'added'">
                <template v-if="r.b">{{ r.b }}</template>
                <template v-else><span class="text-ink-4" aria-hidden="true">–</span><span class="sr-only">Empty</span></template>
              </template>
              <template v-else><span :class="['mr-1 select-none font-mono font-semibold', RED.text]" aria-hidden="true">-</span><del :class="['line-through', RED.text]"><span class="sr-only">Removed: </span>{{ r.b }}</del></template>
            </td>
            <td :class="['px-3 py-2 align-top [overflow-wrap:anywhere]', r.state === 'same' && 'text-ink-3']">
              <template v-if="r.state === 'same'">
                <template v-if="r.a">{{ r.a }}</template>
                <template v-else><span class="text-ink-4" aria-hidden="true">–</span><span class="sr-only">Empty</span></template>
              </template>
              <span v-else-if="r.state === 'removed'" :class="[TAG, RED.soft]">Removed</span>
              <template v-else>
                <span :class="['mr-1 select-none font-mono font-semibold', GREEN.text]" aria-hidden="true">+</span><ins :class="['font-medium no-underline', GREEN.text]"><span class="sr-only">Added: </span>{{ r.a }}</ins>
                <span v-if="r.state === 'added'" :class="[TAG, GREEN.soft, 'ml-1.5']">Added</span>
              </template>
            </td>
          </tr>
          <tr v-if="!shownFields.length"><td colspan="3" class="px-3 py-5 text-center text-ink-3">Nothing changed.</td></tr>
        </tbody>
      </table>
      <div v-else-if="!summary" class="px-3 py-5 text-center text-ink-3">No fields to compare.</div>
      <button v-if="onlyChanged && sameCount" type="button" data-toggle-same :aria-expanded="showSame" :class="[GAP, 'border-t border-line']" @click="toggleSame">
        <Icon :name="showSame ? 'chevrons-down-up' : 'chevrons-up-down'" />{{ showSame ? 'Hide' : 'Show' }} {{ sameCount }} unchanged
      </button>
    </template>

    <!-- Text too long to diff: plain before and after -->
    <template v-else-if="diff.tooLong">
      <div data-summary class="flex items-center gap-2 border-b border-line bg-surface-2 px-3 py-2 text-[12.5px] text-ink-3 [&_svg]:size-4"><Icon name="info" />Too long to compare line by line. Before and after are shown in full.</div>
      <div class="@container">
        <div class="grid grid-cols-1 @2xl:grid-cols-2">
          <section v-for="(side, i) in [[beforeLabel, before], [afterLabel, after]]" :key="i" :class="['min-w-0', i && 'border-t border-line @2xl:border-l @2xl:border-t-0']">
            <h4 class="border-b border-line px-3 py-1.5 text-xs font-semibold text-ink-3">{{ side[0] }}</h4>
            <pre tabindex="0" :aria-label="side[0]" :class="['overflow-auto whitespace-pre-wrap px-3 py-2 leading-5 text-ink scrollbar-thin [overflow-wrap:anywhere] focus-visible:focus-ring', mono ? 'font-mono text-[12.5px]' : 'font-sans']" :style="{ maxHeight: maxHeight || '320px' }">{{ side[1] }}</pre>
          </section>
        </div>
      </div>
    </template>

    <!-- Text: the line diff -->
    <template v-else>
      <div v-if="summary" data-summary class="flex flex-wrap items-center gap-x-2 gap-y-1 border-b border-line bg-surface-2 px-3 py-2 text-[12.5px] text-ink-3">
        <template v-if="identical"><Icon name="check-circle" class="!size-4 text-emerald-600 dark:text-emerald-400" />{{ nothing ? 'Nothing to compare' : 'No changes' }}</template>
        <template v-else>
          <span aria-hidden="true" class="num font-mono font-semibold"><span :class="GREEN.text">+{{ diff.added }}</span> <span :class="RED.text">-{{ diff.removed }}</span></span>
          <span>{{ plural(diff.added, 'line') }} added, {{ diff.removed }} removed</span>
        </template>
      </div>
      <div v-if="!nothing" ref="scroller" tabindex="-1" role="region" :aria-label="label || 'Changes'" :class="['outline-none', maxHeight && 'overflow-y-auto scrollbar-thin']" :style="maxHeight && { maxHeight }">
        <table :class="['w-full border-collapse leading-5', split && 'table-fixed', mono ? 'font-mono text-[12.5px]' : 'text-[13px]']">
          <caption class="sr-only">{{ label || 'Changes' }}, {{ split ? 'before and after side by side' : 'line by line' }}</caption>
          <colgroup v-if="split">
            <col v-if="lineNumbers" class="w-10" /><col class="w-5" /><col /><col v-if="lineNumbers" class="w-10" /><col class="w-5" /><col />
          </colgroup>
          <thead :class="!split && 'sr-only'">
            <tr v-if="split" class="border-b border-line text-left font-sans text-xs text-ink-3">
              <th scope="col" :colspan="cols / 2" class="px-3 py-1.5 font-semibold">{{ beforeLabel }}</th>
              <th scope="col" :colspan="cols / 2" class="border-l border-line px-3 py-1.5 font-semibold">{{ afterLabel }}</th>
            </tr>
            <tr v-else><th v-if="lineNumbers" scope="col">Line before</th><th v-if="lineNumbers" scope="col">Line after</th><th scope="col">Change</th><th scope="col">Text</th></tr>
          </thead>
          <tbody>
            <template v-for="r in rows" :key="r.id">
              <tr v-if="r.k === 'gap'" data-row="gap">
                <td :colspan="cols" class="p-0">
                  <button type="button" data-gap aria-expanded="false" :title="`Show ${plural(r.count, 'unchanged line')}`" :class="[GAP, 'border-y border-line']" @click="expand(r)"><Icon name="chevrons-up-down" />{{ plural(r.count, 'unchanged line') }}</button>
                </td>
              </tr>
              <!-- side by side -->
              <tr v-else-if="split" :data-row="r.k">
                <template v-if="r.k === 'same'">
                  <td v-if="lineNumbers" :class="[NUM, 'text-ink-4']">{{ r.line.a }}</td><td :class="MARK" /><td :class="TEXT"><LineText :line="r.line" kind="same" /></td>
                  <td v-if="lineNumbers" :class="[NUM, 'border-l border-line text-ink-4']">{{ r.line.b }}</td><td :class="[MARK, !lineNumbers && 'border-l border-line']" /><td :class="TEXT"><LineText :line="r.line" kind="same" /></td>
                </template>
                <template v-else>
                  <template v-if="r.del">
                    <td v-if="lineNumbers" :class="[NUM, ROW.del]">{{ r.del.a }}</td><td :class="[MARK, ROW.del]" aria-hidden="true">-</td>
                    <td :class="[TEXT, ROW.del, '!text-ink']"><span class="sr-only">Removed: </span><LineText :line="r.del" kind="del" /></td>
                  </template>
                  <td v-else :colspan="cols / 2" class="bg-surface-2"><span class="sr-only">Nothing on this side</span></td>
                  <template v-if="r.add">
                    <td v-if="lineNumbers" :class="[NUM, ROW.add, 'border-l border-line']">{{ r.add.b }}</td><td :class="[MARK, ROW.add, !lineNumbers && 'border-l border-line']" aria-hidden="true">+</td>
                    <td :class="[TEXT, ROW.add, '!text-ink']"><span class="sr-only">Added: </span><LineText :line="r.add" kind="add" /></td>
                  </template>
                  <td v-else :colspan="cols / 2" class="border-l border-line bg-surface-2"><span class="sr-only">Nothing on this side</span></td>
                </template>
              </tr>
              <!-- one column -->
              <tr v-else :data-row="r.k" :class="ROW[r.k]">
                <td v-if="lineNumbers" :class="[NUM, r.k === 'same' && 'text-ink-4']">{{ r.line.a }}</td>
                <td v-if="lineNumbers" :class="[NUM, '!pl-0', r.k === 'same' && 'text-ink-4']">{{ r.line.b }}</td>
                <td :class="MARK" aria-hidden="true">{{ r.k === 'del' ? '-' : r.k === 'add' ? '+' : '' }}</td>
                <td :class="TEXT"><span v-if="r.k !== 'same'" class="sr-only">{{ r.k === 'del' ? 'Removed: ' : 'Added: ' }}</span><LineText :line="r.line" :kind="r.k" /></td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
      <span class="sr-only" aria-live="polite">{{ live }}</span>
    </template>
  </div>
</template>
