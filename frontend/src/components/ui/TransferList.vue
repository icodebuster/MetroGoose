<script setup>
/**
 * Two lists side by side, Available and Chosen, with buttons to move the ticked rows across. For picking several things from a long
 * list where the order of the picks, or seeing all of them at once, matters: the columns of a table, the crew on a project.
 * <TransferList v-model="columns" :items="allColumns" sortable available-label="Hidden" chosen-label="Shown" label="Table columns" />
 * items: strings, or [{ value, label, sub, disabled, group }]. sub is a second line. group puts a heading over the items that share it
 *   (on the Available side). A disabled item stays on the side it is on: it cannot be ticked or moved (a column that is always shown).
 * v-model: the chosen values, in order. New picks go to the end.
 * sortable: the order of the Chosen side can be changed, with the up / down buttons in its heading or Alt+Up / Alt+Down in the list.
 * max: the most that can be chosen. Adding more than fit is refused, and the line under the lists says why.
 * searchable (default true): a search box over each list. move-all (default true): the "all" buttons. height: of each list ('264px').
 * disabled: nothing can be ticked or moved. label: the name of the whole control for screen readers.
 * Mouse: click a row to tick it, Shift+click to tick a range, double-click to move one row across.
 * Keys, in a list: Up / Down (Home / End) move, Space ticks, Shift+arrows or Shift+Space tick a range, Ctrl or Cmd+A ticks every row
 *   (again to clear), Enter moves the current row across, Esc clears the ticks.
 * After a move by Enter or double-click, focus stays in the list on the row that took its place; after a button, it goes to the moved
 *   row on the other side. Every move is announced to screen readers.
 * In a container narrower than 576px the lists stack and the buttons between them point down and up.
 * Slot #item="{ item, side }" replaces a row's text (side is 'available' or 'chosen').
 * Emits move { values, to: 'chosen' | 'available' } and reorder { values, direction: -1 | 1 }.
 */
import { computed, nextTick, reactive, ref, useId } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  items: { type: Array, default: () => [] },
  availableLabel: { type: String, default: 'Available' },
  chosenLabel: { type: String, default: 'Chosen' },
  sortable: Boolean,
  max: Number,
  searchable: { type: Boolean, default: true },
  moveAll: { type: Boolean, default: true },
  height: { type: String, default: '264px' },
  disabled: Boolean,
  label: String,
})
const model = defineModel({ type: Array, default: () => [] })
const emit = defineEmits(['move', 'reorder'])
const uid = 'tl-' + useId()
const SIDES = ['a', 'mid', 'c'] // a = available, c = chosen
const other = (side) => (side === 'a' ? 'c' : 'a')
const sideName = (side) => (side === 'a' ? 'available' : 'chosen')
const title = (side) => (side === 'a' ? props.availableLabel : props.chosenLabel)

const all = computed(() => props.items.map((x) => (x && typeof x === 'object' ? { ...x, label: String(x.label ?? x.value ?? '') } : { value: x, label: String(x) })))
const byValue = computed(() => new Map(all.value.map((o) => [o.value, o])))
const chosenValues = computed(() => (model.value || []).filter((v) => byValue.value.has(v)))
const full = computed(() => {
  const set = new Set(chosenValues.value)
  // Grouped items are listed group by group, in the order the groups first appear.
  const groups = [...new Set(all.value.map((o) => o.group || ''))]
  const a = all.value.filter((o) => !set.has(o.value))
  return { a: groups.flatMap((g) => a.filter((o) => (o.group || '') === g)), c: chosenValues.value.map((v) => byValue.value.get(v)) }
})

const q = reactive({ a: '', c: '' })
const ticked = reactive({ a: new Set(), c: new Set() })
const active = reactive({ a: null, c: null }) // the value of the row the keyboard is on
const anchor = { a: null, c: null } // where a Shift range starts, and the ticks as they were when it started
const base = { a: null, c: null }
const lists = { a: null, c: null }
const live = ref('')
function say(msg) { live.value = ''; nextTick(() => { live.value = msg }) }

const match = (o, t) => !t || `${o.label} ${o.sub || ''}`.toLowerCase().includes(t)
const shown = computed(() => ({ a: full.value.a.filter((o) => match(o, q.a.trim().toLowerCase())), c: full.value.c.filter((o) => match(o, q.c.trim().toLowerCase())) }))
/** Rows under their group headings. The Chosen side is one run, in the order chosen. */
const sections = computed(() => {
  const out = { a: [], c: shown.value.c.length ? [{ group: '', rows: shown.value.c.map((o, i) => ({ o, i })) }] : [] }
  shown.value.a.forEach((o, i) => {
    const g = o.group || ''
    let s = out.a[out.a.length - 1]
    if (!s || s.group !== g) out.a.push(s = { group: g, rows: [] })
    s.rows.push({ o, i })
  })
  return out
})
const locked = (o) => props.disabled || !!o.disabled
const isTicked = (side, o) => ticked[side].has(o.value) && !locked(o)
const tickedIn = (side) => full.value[side].filter((o) => isTicked(side, o))
const movable = (side) => shown.value[side].filter((o) => !locked(o))
const headState = (side) => { const m = movable(side), n = m.filter((o) => ticked[side].has(o.value)).length; return !n ? 'false' : n === m.length ? 'true' : 'mixed' }
const room = computed(() => (props.max == null ? Infinity : Math.max(0, props.max - chosenValues.value.length)))
const over = computed(() => tickedIn('a').length > room.value)
const position = (o) => chosenValues.value.indexOf(o.value) + 1

/* ---- ticking ---- */
function setActive(side, value, scroll = true) {
  active[side] = value
  if (scroll) nextTick(() => {
    const box = lists[side], el = box?.querySelector('[data-active="true"]')
    if (!el) return
    const b = box.getBoundingClientRect(), r = el.getBoundingClientRect(), z = currentZoom()
    if (r.top < b.top) box.scrollTop -= (b.top - r.top) / z
    else if (r.bottom > b.bottom) box.scrollTop += (r.bottom - b.bottom) / z
  })
}
function toggle(side, o) {
  anchor[side] = o.value; base[side] = null
  if (locked(o)) return
  const next = new Set(ticked[side])
  if (next.has(o.value)) next.delete(o.value); else next.add(o.value)
  ticked[side] = next
}
/** Tick everything from the anchor to `value`, on top of what was ticked when the range began. */
function rangeTo(side, value) {
  const list = shown.value[side]
  let from = list.findIndex((o) => o.value === anchor[side])
  const to = list.findIndex((o) => o.value === value)
  if (to < 0) return
  if (from < 0) { from = to; anchor[side] = value }
  if (!base[side]) base[side] = new Set(ticked[side])
  const next = new Set(base[side])
  for (let i = Math.min(from, to); i <= Math.max(from, to); i++) if (!locked(list[i])) next.add(list[i].value)
  ticked[side] = next
}
function tickAll(side) {
  if (props.disabled) return
  const m = movable(side), next = new Set(ticked[side])
  if (m.length && m.every((o) => next.has(o.value))) m.forEach((o) => next.delete(o.value)); else m.forEach((o) => next.add(o.value))
  ticked[side] = next; base[side] = null
  say(`${m.filter((o) => next.has(o.value)).length} of ${full.value[side].length} ticked in ${title(side)}`)
}

/* ---- moving ---- */
const names = (list) => (list.length === 1 ? list[0].label : `${list.length} items`)
function focusList(side) { lists[side]?.focus({ preventScroll: true }) }
/** Move `rows` off `side`. via: 'list' (Enter, double-click) keeps focus in that list; 'button' sends it after the rows. */
function move(side, rows, via) {
  rows = rows.filter((o) => !locked(o))
  if (!rows.length) return false
  if (side === 'a' && rows.length > room.value) {
    say(room.value ? `Only ${room.value} more can be added: the limit is ${props.max}` : `The limit of ${props.max} is reached. Remove one to add another.`)
    return false
  }
  const values = rows.map((o) => o.value)
  const at = shown.value[side].findIndex((o) => o.value === (via === 'list' ? values[0] : active[side]))
  const gone = new Set(values)
  model.value = side === 'a' ? [...chosenValues.value, ...values] : chosenValues.value.filter((v) => !gone.has(v))
  ticked[side] = new Set([...ticked[side]].filter((v) => !gone.has(v)))
  anchor[side] = null; base[side] = null
  const dest = other(side)
  emit('move', { values, to: sideName(dest) })
  say(`${names(rows)} ${side === 'a' ? 'added to' : 'removed from'} ${props.chosenLabel}. ${chosenValues.value.length + (side === 'a' ? values.length : -values.length)} chosen.`)
  nextTick(() => {
    const left = shown.value[side]
    if (via === 'list' && left.length) { setActive(side, left[Math.min(Math.max(at, 0), left.length - 1)].value); focusList(side) }
    else {
      if (left.length && !left.some((o) => o.value === active[side])) active[side] = left[Math.min(Math.max(at, 0), left.length - 1)].value
      const there = shown.value[dest]
      setActive(dest, (there.find((o) => o.value === values[0]) || there[0])?.value ?? null)
      focusList(dest)
    }
  })
  return true
}
const moveTicked = (side) => move(side, tickedIn(side), 'button')
const moveEvery = (side) => move(side, movable(side), 'button')

/** Chosen side: move the ticked rows (or the current row) one place up or down, keeping them in their own order. */
const sortTargets = () => { const t = tickedIn('c'); return t.length ? t : full.value.c.filter((o) => o.value === active.c && !locked(o)) }
function canSort(dir) {
  if (!props.sortable || props.disabled) return false
  const set = new Set(sortTargets().map((o) => o.value)), v = chosenValues.value
  return v.some((x, i) => set.has(x) && v[i + dir] !== undefined && !set.has(v[i + dir]))
}
function reorder(dir) {
  if (!canSort(dir)) return
  const rows = sortTargets(), set = new Set(rows.map((o) => o.value)), v = chosenValues.value.slice()
  const idx = v.map((_, i) => i)
  for (const i of dir < 0 ? idx : idx.reverse()) {
    const j = i + dir
    if (set.has(v[i]) && j >= 0 && j < v.length && !set.has(v[j])) [v[i], v[j]] = [v[j], v[i]]
  }
  model.value = v
  emit('reorder', { values: rows.map((o) => o.value), direction: dir })
  say(rows.length === 1 ? `${rows[0].label} moved to position ${v.indexOf(rows[0].value) + 1} of ${v.length}` : `${rows.length} items moved ${dir < 0 ? 'up' : 'down'}`)
  if (active.c != null) setActive('c', active.c)
}

/* ---- mouse and keys ---- */
function onClick(e, side, o) {
  if (props.disabled) return
  setActive(side, o.value, false)
  if (e.shiftKey && anchor[side] != null) rangeTo(side, o.value); else toggle(side, o)
}
function onFocus(side) {
  const list = shown.value[side]
  if (list.length && !list.some((o) => o.value === active[side])) setActive(side, list[0].value, false)
}
function onKey(e, side) {
  if (props.disabled) return
  const list = shown.value[side], n = list.length
  const i = list.findIndex((o) => o.value === active[side])
  const k = e.key
  const go = (to) => {
    e.preventDefault()
    if (!n) return
    to = Math.max(0, Math.min(n - 1, to))
    if (e.shiftKey) { if (anchor[side] == null && i >= 0) anchor[side] = list[i].value; rangeTo(side, list[to].value) } else { anchor[side] = list[to].value; base[side] = null }
    setActive(side, list[to].value)
  }
  if ((k === 'ArrowDown' || k === 'ArrowUp') && e.altKey) { e.preventDefault(); if (side === 'c') reorder(k === 'ArrowDown' ? 1 : -1) }
  else if (k === 'ArrowDown') go(i + 1)
  else if (k === 'ArrowUp') go(i < 0 ? n - 1 : i - 1)
  else if (k === 'Home') go(0)
  else if (k === 'End') go(n - 1)
  else if (k === ' ') { e.preventDefault(); if (i >= 0) { if (e.shiftKey && anchor[side] != null) rangeTo(side, list[i].value); else toggle(side, list[i]) } }
  else if (k === 'Enter') { e.preventDefault(); if (i >= 0) move(side, [list[i]], 'list') }
  else if ((k === 'a' || k === 'A') && (e.ctrlKey || e.metaKey)) { e.preventDefault(); tickAll(side) }
  else if (k === 'Escape' && tickedIn(side).length) { e.preventDefault(); e.stopPropagation(); ticked[side] = new Set(); base[side] = null; say('Ticks cleared') }
}
const hint = computed(() => {
  if (props.max == null) return ''
  const n = chosenValues.value.length, t = tickedIn('a').length
  if (over.value) return room.value ? `${t} ticked, but only ${room.value} more can be added. The limit is ${props.max}.` : `The limit of ${props.max} is reached. Remove one to add another.`
  return `${n} of ${props.max} chosen.`
})
const BOX = 'grid size-4 shrink-0 place-items-center rounded border-[1.5px] [&_svg]:!size-3'
const BOX_ON = 'border-brand-500 bg-brand-500 text-on-brand'
const BOX_OFF = 'border-line-strong bg-surface'
const SORT = 'grid size-6 shrink-0 place-items-center rounded-md text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:opacity-35 disabled:hover:bg-transparent disabled:hover:text-ink-3 [&_svg]:size-4'
</script>
<template>
  <div role="group" :aria-label="label" data-transfer-list class="@container relative min-w-0">
    <div class="flex flex-col gap-2.5 @xl:grid @xl:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] @xl:gap-3">
      <template v-for="side in SIDES" :key="side">
        <!-- The buttons between the lists. Stacked, the same arrows are turned a quarter so they point down and up. -->
        <div v-if="side === 'mid'" data-moves class="flex items-center justify-center gap-2 @xl:flex-col [&_svg]:rotate-90 @xl:[&_svg]:rotate-0">
          <Btn size="sm" icon="chevron-right" title="Add ticked" data-act="add" :aria-describedby="hint ? `${uid}-hint` : undefined" :disabled="disabled || !tickedIn('a').length || over" @click="moveTicked('a')" />
          <Btn v-if="moveAll" size="sm" icon="chevrons-right" title="Add all" data-act="add-all" :disabled="disabled || !movable('a').length || movable('a').length > room" @click="moveEvery('a')" />
          <Btn size="sm" icon="chevron-left" title="Remove ticked" data-act="remove" :disabled="disabled || !tickedIn('c').length" @click="moveTicked('c')" />
          <Btn v-if="moveAll" size="sm" icon="chevrons-left" title="Remove all" data-act="remove-all" :disabled="disabled || !movable('c').length" @click="moveEvery('c')" />
        </div>
        <section v-else :data-side="sideName(side)" :class="['flex min-w-0 flex-col overflow-hidden rounded-xl border border-line bg-surface', disabled && 'opacity-70']">
          <header class="flex min-h-10 items-center gap-2.5 border-b border-line bg-surface-2 px-3 py-1.5">
            <button type="button" role="checkbox" :aria-checked="headState(side)" :aria-label="`Tick all in ${title(side)}`" :disabled="disabled || !movable(side).length" data-tick-all
              :class="[BOX, headState(side) === 'false' ? BOX_OFF : BOX_ON, 'focus-visible:focus-ring disabled:opacity-50']" @click="tickAll(side)">
              <Icon v-if="headState(side) !== 'false'" :name="headState(side) === 'mixed' ? 'minus' : 'check'" />
            </button>
            <span :id="`${uid}-${side}-title`" class="min-w-0 flex-1 truncate text-[13px] font-semibold text-ink">{{ title(side) }}<span v-if="side === 'c' && max != null" class="ml-1.5 font-normal text-ink-3">up to {{ max }}</span></span>
            <span data-count class="num shrink-0 text-xs text-ink-3">{{ tickedIn(side).length }} of {{ full[side].length }}<span class="sr-only"> ticked</span></span>
            <span v-if="side === 'c' && sortable" class="-mr-1.5 flex shrink-0 items-center">
              <button type="button" title="Move up" aria-label="Move up" data-act="up" :disabled="!canSort(-1)" :class="SORT" @click="reorder(-1)"><Icon name="arrow-up" /></button>
              <button type="button" title="Move down" aria-label="Move down" data-act="down" :disabled="!canSort(1)" :class="SORT" @click="reorder(1)"><Icon name="arrow-down" /></button>
            </span>
          </header>
          <label v-if="searchable" class="flex h-9 items-center gap-2 border-b border-line px-3 text-ink-4 focus-within:shadow-[inset_0_0_0_2px_var(--color-brand-500)] [&_svg]:size-4">
            <Icon name="search" />
            <input v-model="q[side]" type="text" :disabled="disabled" :placeholder="`Search ${title(side).toLowerCase()}`" :aria-label="`Search ${title(side)}`" :aria-controls="`${uid}-${side}`" autocomplete="off"
              class="min-w-0 flex-1 bg-transparent text-[13px] text-ink outline-none placeholder:text-ink-4" @keydown.down.prevent="focusList(side)" @keydown.esc="q[side] && ($event.stopPropagation(), (q[side] = ''))" />
            <button v-if="q[side]" type="button" aria-label="Clear search" title="Clear search" class="-mr-1 grid size-6 place-items-center rounded-md hover:bg-surface-3 hover:text-ink focus-visible:focus-ring [&_svg]:!size-3.5" @click="q[side] = ''"><Icon name="x" /></button>
          </label>
          <div :id="`${uid}-${side}`" :ref="(el) => (lists[side] = el)" role="listbox" aria-multiselectable="true" :aria-labelledby="`${uid}-${side}-title`" :aria-disabled="disabled || undefined"
            :tabindex="disabled ? -1 : 0" :aria-activedescendant="active[side] != null && shown[side].some((o) => o.value === active[side]) ? `${uid}-${side}-${shown[side].findIndex((o) => o.value === active[side])}` : undefined"
            class="group/list relative overflow-y-auto overscroll-contain py-1 outline-none scrollbar-thin focus-visible:shadow-[inset_0_0_0_2px_var(--color-brand-500)]" :style="{ height }"
            @keydown="onKey($event, side)" @focus="onFocus(side)">
            <div v-for="s in sections[side]" :key="s.group" :role="s.group ? 'group' : 'presentation'" :aria-label="s.group || undefined">
              <div v-if="s.group" role="presentation" class="eyebrow px-3 pb-1 pt-2 !text-[10.5px]">{{ s.group }}</div>
              <div v-for="{ o, i } in s.rows" :id="`${uid}-${side}-${i}`" :key="o.value" role="option" :aria-selected="isTicked(side, o)" :aria-disabled="locked(o) || undefined"
                :data-value="o.value" :data-active="active[side] === o.value" :title="o.disabled ? (side === 'c' ? 'Always included' : 'Not available') : undefined"
                :class="['mx-1 flex select-none items-start gap-2.5 rounded-md px-2 py-1.5 text-[13.5px] leading-5', locked(o) ? '!cursor-not-allowed' : 'cursor-pointer hover:bg-surface-2 dark:hover:bg-surface-3',
                  isTicked(side, o) && 'bg-brand-50 hover:!bg-brand-50', active[side] === o.value && 'group-focus-visible/list:outline group-focus-visible/list:outline-2 group-focus-visible/list:-outline-offset-2 group-focus-visible/list:outline-brand-500']"
                @click="onClick($event, side, o)" @dblclick="!disabled && move(side, [o], 'list')">
                <span aria-hidden="true" :class="[BOX, 'mt-0.5', isTicked(side, o) ? BOX_ON : BOX_OFF, o.disabled && 'opacity-40']"><Icon v-if="isTicked(side, o)" name="check" /></span>
                <span :class="['min-w-0 flex-1', o.disabled && 'opacity-60']">
                  <slot name="item" :item="o" :side="sideName(side)">
                    <span class="block truncate text-ink" :title="o.label">{{ o.label }}</span>
                    <span v-if="o.sub" class="block truncate text-xs leading-[18px] text-ink-3">{{ o.sub }}</span>
                  </slot>
                </span>
                <Icon v-if="o.disabled" name="lock" class="mt-0.5 !size-3.5 text-ink-4" />
                <span v-else-if="side === 'c' && sortable" aria-hidden="true" class="num mt-px shrink-0 text-xs text-ink-4">{{ position(o) }}</span>
              </div>
            </div>
            <div v-if="!shown[side].length" role="presentation" class="grid h-full place-items-center px-4 text-center text-[13px] text-ink-3">
              {{ q[side].trim() ? `No matches for "${q[side].trim()}"` : side === 'a' ? (all.length ? 'Everything is chosen' : 'Nothing to choose from') : 'Nothing chosen yet' }}
            </div>
          </div>
        </section>
      </template>
    </div>
    <p v-if="hint" :id="`${uid}-hint`" data-hint :class="['mt-2 text-[12.5px] leading-[18px]', over ? 'text-amber-700 dark:text-amber-300' : 'text-ink-3']">{{ hint }}</p>
    <span class="sr-only" aria-live="polite" aria-atomic="true">{{ live }}</span>
  </div>
</template>
