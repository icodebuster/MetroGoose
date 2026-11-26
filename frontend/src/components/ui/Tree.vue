<script setup>
/**
 * Collapsible hierarchy: projects > sub projects > tasks, product categories, folders.
 * <Tree :nodes="nodes" v-model="selected" v-model:expanded="open" :filter="q" @select="(node) => ..." />
 * nodes: [{ key, label, icon?, children?, meta?, disabled? }]. meta is short text on the right (a code, a count, an amount).
 * v-model: key of the selected node. v-model:expanded: keys of the open parents (leave off to manage it locally).
 * checkable: tri-state checkboxes; v-model:checked holds the checked LEAF keys, and parents show checked / mixed from them.
 * Click the chevron (or double-click the row) to open a parent. In checkable mode a row click toggles its checkbox instead of selecting.
 * filter: text to match against labels. Matches are highlighted, their ancestors are opened, and everything else is hidden.
 * Keyboard: Up / Down move, Right opens (or goes to the first child), Left closes (or goes to the parent),
 * Home / End, Enter selects, Space toggles the checkbox (or selects). Slots: #label="{ node }", #meta="{ node }".
 */
import { computed, nextTick, ref, watch } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  nodes: { type: Array, required: true },
  checkable: Boolean,
  filter: { type: String, default: '' },
  label: { type: String, default: 'Tree' },
  emptyText: { type: String, default: 'Nothing here yet' },
})
const selected = defineModel({ type: [String, Number], default: null })
const expanded = defineModel('expanded', { type: Array, default: () => [] })
const checked = defineModel('checked', { type: Array, default: () => [] })
const emit = defineEmits(['select'])
const root = ref(null)

/* ---- structure ---- */
const index = computed(() => {
  const byKey = new Map(), parent = new Map(), leaves = new Map()
  const walk = (list, p) => list.forEach((n) => {
    byKey.set(n.key, n); parent.set(n.key, p)
    if (n.children?.length) walk(n.children, n.key)
  })
  walk(props.nodes, null)
  const leafKeys = (n) => (n.children?.length ? n.children.flatMap(leafKeys) : n.disabled ? [] : [n.key])
  byKey.forEach((n, k) => leaves.set(k, leafKeys(n)))
  return { byKey, parent, leaves }
})

/* ---- filter ---- */
const term = computed(() => props.filter.trim().toLowerCase())
const hit = (n) => n.label.toLowerCase().includes(term.value)
// Keys to show while filtering: matches, their ancestors (forced open) and the subtrees under matches.
const visibleSet = computed(() => {
  if (!term.value) return null
  const show = new Set(), open = new Set()
  const walk = (list, ancestorHit) => list.reduce((any, n) => {
    const self = hit(n)
    const below = n.children?.length ? walk(n.children, ancestorHit || self) : false
    if (self || below || ancestorHit) show.add(n.key)
    if (below) open.add(n.key)
    return any || self || below
  }, false)
  walk(props.nodes, false)
  return { show, open }
})
const isOpen = (k) => expanded.value.includes(k) || !!visibleSet.value?.open.has(k)
function parts(label) {
  const t = term.value, i = t ? label.toLowerCase().indexOf(t) : -1
  return i < 0 ? [{ t: label }] : [{ t: label.slice(0, i) }, { t: label.slice(i, i + t.length), m: true }, { t: label.slice(i + t.length) }]
}

/* ---- visible rows (flat, so arrow keys are simple) ---- */
const rows = computed(() => {
  const out = []
  const walk = (list, depth, parentKey) => {
    const shown = visibleSet.value ? list.filter((n) => visibleSet.value.show.has(n.key)) : list
    shown.forEach((n, i) => {
      const kids = !!n.children?.length
      out.push({ node: n, depth, parentKey, kids, open: kids && isOpen(n.key), pos: i + 1, size: shown.length })
      if (kids && isOpen(n.key)) walk(n.children, depth + 1, n.key)
    })
  }
  walk(props.nodes, 0, null)
  return out
})

/* ---- checkboxes ---- */
const checkedSet = computed(() => new Set(checked.value))
function checkState(n) {
  const leaves = index.value.leaves.get(n.key) || []
  if (!leaves.length) return checkedSet.value.has(n.key) ? 'true' : 'false'
  const on = leaves.filter((k) => checkedSet.value.has(k)).length
  return on === 0 ? 'false' : on === leaves.length ? 'true' : 'mixed'
}
function toggleCheck(n) {
  if (n.disabled) return
  const leaves = index.value.leaves.get(n.key) || []
  const next = new Set(checked.value)
  const on = checkState(n) !== 'true'
  leaves.forEach((k) => (on ? next.add(k) : next.delete(k)))
  checked.value = [...next]
}

/* ---- expand, select, focus ---- */
function setOpen(k, open) {
  if (open === expanded.value.includes(k)) return
  expanded.value = open ? [...expanded.value, k] : expanded.value.filter((x) => x !== k)
}
function toggleOpen(r) { setOpen(r.node.key, !r.open) }
function select(n) {
  if (n.disabled) return
  selected.value = n.key
  emit('select', n)
}
const focusKey = ref(null)
const tabKey = computed(() => (rows.value.some((r) => r.node.key === focusKey.value) ? focusKey.value : rows.value.some((r) => r.node.key === selected.value) ? selected.value : rows.value[0]?.node.key))
function focusRow(k) {
  focusKey.value = k
  nextTick(() => root.value?.querySelector(`[data-key="${CSS.escape(String(k))}"]`)?.focus())
}
function activate(r) {
  focusKey.value = r.node.key
  if (props.checkable) toggleCheck(r.node)
  else select(r.node)
}
function onKey(e, r) {
  const i = rows.value.indexOf(r)
  const k = e.key
  if (k === 'ArrowDown') { e.preventDefault(); const n = rows.value[i + 1]; if (n) focusRow(n.node.key) }
  else if (k === 'ArrowUp') { e.preventDefault(); const p = rows.value[i - 1]; if (p) focusRow(p.node.key) }
  else if (k === 'Home') { e.preventDefault(); focusRow(rows.value[0].node.key) }
  else if (k === 'End') { e.preventDefault(); focusRow(rows.value[rows.value.length - 1].node.key) }
  else if (k === 'ArrowRight') { e.preventDefault(); if (r.kids && !r.open) setOpen(r.node.key, true); else if (r.kids) focusRow(rows.value[i + 1]?.node.key ?? r.node.key) }
  else if (k === 'ArrowLeft') { e.preventDefault(); if (r.kids && r.open && expanded.value.includes(r.node.key)) setOpen(r.node.key, false); else if (r.parentKey != null) focusRow(r.parentKey) }
  else if (k === 'Enter') { e.preventDefault(); if (props.checkable) toggleCheck(r.node); else select(r.node) }
  else if (k === ' ') { e.preventDefault(); activate(r) }
}
// Keep the focused row valid when rows disappear (collapse, filter).
watch(rows, (list) => { if (focusKey.value != null && !list.some((r) => r.node.key === focusKey.value)) focusKey.value = null })

const BOX = { true: 'border-brand-500 bg-brand-500 text-on-brand', mixed: 'border-brand-500 bg-brand-500 text-on-brand', false: 'border-line-strong bg-surface' }
</script>
<template>
  <div ref="root" role="tree" :aria-label="label" :aria-multiselectable="checkable || undefined" class="flex min-w-0 flex-col gap-px text-[13px]">
    <div v-for="r in rows" :key="r.node.key" role="treeitem" :data-key="r.node.key" :tabindex="r.node.key === tabKey ? 0 : -1"
      :aria-level="r.depth + 1" :aria-setsize="r.size" :aria-posinset="r.pos" :aria-expanded="r.kids ? r.open : undefined"
      :aria-selected="checkable ? undefined : r.node.key === selected" :aria-checked="checkable ? checkState(r.node) : undefined" :aria-disabled="r.node.disabled || undefined"
      :class="['group flex h-8 min-w-0 items-center gap-1.5 rounded-md pr-2 outline-none focus-visible:shadow-[inset_0_0_0_2px_var(--color-brand-500)]',
        r.node.disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer',
        !checkable && r.node.key === selected ? 'bg-brand-50 font-semibold text-brand-700' : 'text-ink-2 hover:bg-surface-3']"
      :style="{ paddingLeft: 4 + r.depth * 20 + 'px' }"
      @click="activate(r)" @dblclick="r.kids && toggleOpen(r)" @keydown="onKey($event, r)" @focus="focusKey = r.node.key">
      <span v-if="r.kids" class="grid size-5 shrink-0 place-items-center rounded text-ink-4 hover:bg-line hover:text-ink [&_svg]:size-3.5" aria-hidden="true" @click.stop="toggleOpen(r)">
        <Icon name="chevron-right" :class="['transition-transform duration-150 motion-reduce:transition-none', r.open && 'rotate-90']" />
      </span>
      <span v-else class="size-5 shrink-0" />
      <span v-if="checkable" aria-hidden="true" :class="['grid size-4 shrink-0 place-items-center rounded border-[1.5px] [&_svg]:size-3', BOX[checkState(r.node)]]">
        <Icon v-if="checkState(r.node) === 'true'" name="check" />
        <Icon v-else-if="checkState(r.node) === 'mixed'" name="minus" />
      </span>
      <Icon v-if="r.node.icon" :name="r.node.icon" :class="['!size-4', !checkable && r.node.key === selected ? 'text-brand-600' : 'text-ink-4']" />
      <span class="min-w-0 flex-1 truncate">
        <slot name="label" :node="r.node">
          <template v-for="(p, i) in parts(r.node.label)" :key="i"><mark v-if="p.m" class="rounded-sm bg-amber-100 text-ink dark:bg-amber-500/30">{{ p.t }}</mark><template v-else>{{ p.t }}</template></template>
        </slot>
      </span>
      <span v-if="r.node.meta != null || $slots.meta" class="num shrink-0 text-[12px] font-normal text-ink-4"><slot name="meta" :node="r.node">{{ r.node.meta }}</slot></span>
    </div>
    <div v-if="!rows.length" class="px-3 py-6 text-center text-[13px] text-ink-3">{{ term ? `No matches for "${filter.trim()}"` : emptyText }}</div>
  </div>
</template>
