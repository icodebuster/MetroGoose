<script setup>
/**
 * Pick a person, or several, from the team: a lead owner, a project manager, the crew on a work order.
 * <PeoplePicker v-model="ownerId" :people="team" :recent="[3, 5]" :me="1" clearable />
 * <PeoplePicker v-model="crewIds" :people="crew" multiple :max="4" placeholder="Add crew..." />
 * people: [{ id, name, sub?, email? }]. sub is the role shown under the name. Typing filters on name, role and email (every word must match);
 *   a row found by its email shows the email in place of the role.
 * v-model is an id (null when empty), or an array of ids with `multiple`.
 * recent: ids listed first under "Recent" while nothing is typed. me: your own id, which adds an "Assign to me" shortcut at the top (me-label rewords it).
 * multiple: the picked people are chips with a remove button, and Backspace in the empty box removes the last one. max: the most that can be picked.
 * readonly: no field, only the Person (or an AvatarStack and the names for several). clearable, placeholder (default "Unassigned").
 * size="sm", error, disabled and width work as on SelectInput.
 * Keys: type to filter, Up / Down / Home / End move, Enter picks (with `multiple` it toggles and the list stays open), Esc closes, Tab leaves.
 * aria-label, id and aria-describedby go to the input; class and style to the field. Exposes focus().
 */
defineOptions({ inheritAttrs: false })
import { computed, nextTick, ref, useId, watch } from 'vue'
import Avatar from './Avatar.vue'
import AvatarStack from './AvatarStack.vue'
import Icon from './Icon.vue'
import Person from './Person.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
import { reflow, useListNav } from './comboLookup'

const props = defineProps({
  people: { type: Array, default: () => [] },
  multiple: Boolean,
  recent: { type: Array, default: () => [] },
  me: [String, Number],
  meLabel: { type: String, default: 'Assign to me' },
  max: Number,
  readonly: Boolean,
  clearable: Boolean,
  placeholder: { type: String, default: 'Unassigned' },
  disabled: Boolean,
  error: Boolean,
  size: String,
  width: String,
})
const model = defineModel({ type: [String, Number, Array], default: null })
const uid = 'pp-' + useId()

// The parent owns v-model, so the field works from its own list of ids and never reads model.value straight after writing it.
const toList = (v) => (Array.isArray(v) ? [...v] : v == null || v === '' ? [] : [v])
const ids = ref(toList(model.value))
watch(model, (v) => (ids.value = toList(v)), { deep: true })
const byId = computed(() => new Map(props.people.map((p) => [p.id, p])))
const picked = computed(() => ids.value.map((id) => byId.value.get(id) || { id, name: String(id) }))
const full = computed(() => props.multiple && props.max != null && ids.value.length >= props.max)
function commit(next) {
  ids.value = next
  model.value = props.multiple ? next : next[0] ?? null
  nextTick(() => (ids.value = toList(model.value))) // a parent that refused the change wins
}

/* ---- the text box: one person shows their name until the user edits it; with `multiple` it only ever holds the query ---- */
const text = ref('')
const typing = ref(false)
const q = computed(() => (props.multiple || typing.value ? text.value.trim() : ''))
function sync() { typing.value = false; text.value = props.multiple ? '' : picked.value[0]?.name ?? '' }
watch([picked, () => props.multiple], () => { if (!typing.value) sync() }, { immediate: true })

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 240 })
const input = ref(null), listEl = ref(null)
const words = computed(() => q.value.toLowerCase().split(/\s+/).filter(Boolean))
const has = (s, list = words.value) => list.every((w) => String(s || '').toLowerCase().includes(w))
const sections = computed(() => {
  const all = props.people
  let out
  if (words.value.length) out = [{ label: '', rows: all.filter((p) => has(`${p.name} ${p.sub || ''} ${p.email || ''}`)).map((p) => ({ p })) }]
  else {
    const recent = props.recent.map((id) => byId.value.get(id)).filter(Boolean)
    const mine = props.me != null && !ids.value.includes(props.me) ? byId.value.get(props.me) : null
    out = [
      { label: '', rows: mine ? [{ p: mine, me: true }] : [] },
      { label: 'Recent', rows: recent.map((p) => ({ p })) },
      { label: recent.length || mine ? 'Everyone' : '', rows: all.filter((p) => !recent.includes(p)).map((p) => ({ p })) },
    ]
  }
  let n = 0
  return out.filter((s) => s.rows.length).map((s, i) => ({ key: i, label: s.label, rows: s.rows.map((r) => ({ ...r, n: n++ })) }))
})
const flat = computed(() => sections.value.flatMap((s) => s.rows))
const { hi, key: navKey, scroll } = useListNav(() => flat.value.length, listEl)
const isOn = (id) => ids.value.includes(id)
const blocked = (row) => full.value && !isOn(row.p.id)
/** The line under the name: the role, or the email when that is what the search found. */
const subOf = (p) => (words.value.length && p.email && !has(`${p.name} ${p.sub || ''}`) ? p.email : p.sub)
function aim() { hi.value = Math.max(0, q.value || props.multiple ? 0 : flat.value.findIndex((r) => !r.me && r.p.id === ids.value[0])); scroll() }
watch(flat, () => { if (open.value) { aim(); reflow() } })

async function openMenu(keepText) {
  if (props.disabled || open.value) return
  if (!keepText) typing.value = false
  await show()
  aim()
}
watch(open, (v) => { if (!v) sync() })

function choose(row) {
  if (!row || blocked(row)) return
  const id = row.p.id
  if (!props.multiple) {
    commit([id]); sync(); hide()
    // Focus stays in the box: select the name, so the next thing typed starts a new search instead of adding to it.
    nextTick(() => { if (document.activeElement === input.value) input.value.select() })
    return
  }
  const keep = hi.value
  commit(isOn(id) ? ids.value.filter((x) => x !== id) : [...ids.value, id])
  text.value = ''
  // The list stays open for the next pick; the field may have grown a line, so the panel follows it.
  nextTick(() => { hi.value = Math.min(keep, Math.max(0, flat.value.length - 1)); reflow() })
}
function remove(id) { commit(ids.value.filter((x) => x !== id)); input.value?.focus(); reflow() }
function clear() { commit([]); sync(); input.value?.focus(); reflow() }

function onInput(e) { text.value = e.target.value; typing.value = true; if (!open.value) openMenu(true) }
function onKey(e) {
  if (e.isComposing || props.disabled) return
  if (e.key === 'Backspace' && props.multiple && !text.value && ids.value.length) { remove(ids.value[ids.value.length - 1]); return }
  if (!open.value) { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); openMenu() } return }
  if (navKey(e)) return
  if (e.key === 'Enter') { e.preventDefault(); choose(flat.value[hi.value]) }
  else if (e.key === 'Tab') hide()
}
// The panel never takes focus (its mousedown is cancelled), so the input losing focus means the user has left.
function onBlur() { if (open.value) hide() }
function onShellDown(e) { if (props.disabled) return; if (e.target !== input.value) { e.preventDefault(); input.value?.focus() } }
const names = computed(() => picked.value.map((p) => p.name))
const summary = computed(() => (names.value.length <= 2 ? names.value.join(' and ') : `${names.value[0]} and ${names.value.length - 1} others`))
const rest = ({ class: _c, style: _s, ...a }) => a
defineExpose({ focus: () => input.value?.focus() })
const ROW = 'flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-[13.5px]'
</script>
<template>
  <div v-if="readonly" :class="['flex min-w-0 items-center gap-2 text-sm', $attrs.class]" :style="$attrs.style" data-readonly>
    <template v-if="!picked.length">
      <span class="inline-grid size-6 shrink-0 place-items-center rounded-full border border-dashed border-line-strong text-ink-4 [&_svg]:size-3.5"><Icon name="user" /></span>
      <span class="truncate text-ink-3">{{ placeholder }}</span>
    </template>
    <Person v-else-if="!multiple" :name="picked[0].name" :sub="picked[0].sub" />
    <template v-else>
      <AvatarStack :names="names" :max="4" /><span class="min-w-0 truncate text-ink-2" :title="names.join(', ')">{{ summary }}</span>
    </template>
  </div>
  <template v-else>
    <div ref="trigger" :style="[width && { width }, $attrs.style]" @mousedown="onShellDown" @click="openMenu()"
      :class="[INPUT_SHELL, shellSize(size), 'cursor-text', multiple && ['flex-wrap !gap-1.5 !px-2', size === 'sm' ? 'py-[3px]' : 'py-[5px]'],
        open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', disabled && '!cursor-not-allowed !bg-surface-2 !shadow-none dark:text-ink-3', $attrs.class]">
      <template v-if="multiple">
        <span v-for="p in picked" :key="p.id" data-chip class="inline-flex h-6 min-w-0 max-w-full items-center gap-1 rounded-full border border-line bg-surface-3 pl-0.5 pr-1 text-[12.5px] font-medium text-ink-2">
          <Avatar :name="p.name" size="xs" /><span class="truncate">{{ p.name }}</span>
          <button v-if="!disabled" type="button" :aria-label="`Remove ${p.name}`" class="grid size-4 shrink-0 place-items-center rounded-full text-ink-4 hover:bg-line hover:text-ink focus-visible:focus-ring [&_svg]:!size-3" @click.stop="remove(p.id)"><Icon name="x" /></button>
        </span>
      </template>
      <Avatar v-else-if="picked[0] && !typing" :name="picked[0].name" size="xs" />
      <Icon v-else name="user" :class="open && '!text-brand-600'" />
      <input ref="input" v-bind="rest($attrs)" :id="$attrs.id || `${uid}-input`" :value="text" type="text" role="combobox" aria-autocomplete="list" aria-haspopup="listbox"
        :aria-expanded="open" :aria-controls="open ? `${uid}-list` : undefined" :aria-activedescendant="open && flat.length ? `${uid}-${hi}` : undefined" :aria-invalid="error || undefined"
        :placeholder="multiple && picked.length ? (full ? '' : 'Add...') : placeholder" :disabled="disabled" autocomplete="off" autocapitalize="off" spellcheck="false"
        :class="['min-w-0 flex-1 truncate bg-transparent outline-none placeholder:text-ink-4 disabled:cursor-not-allowed', multiple && 'h-6 basis-16 px-1']"
        @input="onInput" @keydown="onKey" @focus="$event.target.select()" @blur="onBlur" />
      <button v-if="clearable && picked.length && !disabled" type="button" tabindex="-1" title="Clear" :aria-label="multiple ? 'Remove everyone' : 'Clear'" class="grid size-5 shrink-0 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5" @click.stop="clear"><Icon name="x" /></button>
      <button type="button" tabindex="-1" :disabled="disabled" :aria-label="open ? 'Hide people' : 'Show people'" class="grid shrink-0 place-items-center disabled:cursor-not-allowed" @click.stop="open ? hide() : openMenu()">
        <Icon name="chevrons-up-down" :class="['!size-4', open && '!text-brand-600']" />
      </button>
    </div>
    <Teleport to="body">
      <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none">
        <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-lg" data-people-panel @mousedown.prevent>
          <div ref="listEl" class="max-h-72 overflow-y-auto overscroll-contain p-1.5">
            <div :id="`${uid}-list`" role="listbox" :aria-label="$attrs['aria-label'] || 'People'" :aria-multiselectable="multiple || undefined">
              <div v-for="s in sections" :key="s.key" role="group" :aria-label="s.label || undefined">
                <div v-if="s.label" class="eyebrow px-2.5 pb-1 pt-2 !text-ink-4" aria-hidden="true">{{ s.label }}</div>
                <div v-for="row in s.rows" :id="`${uid}-${row.n}`" :key="row.n" role="option" :aria-selected="multiple ? isOn(row.p.id) : row.n === hi" :data-hi="row.n === hi" :data-id="row.p.id" :data-me="row.me || undefined"
                  :aria-disabled="blocked(row) || undefined" :class="[ROW, row.n === hi && 'bg-surface-3', blocked(row) && '!cursor-not-allowed opacity-50']" @mousemove="hi = row.n" @click="choose(row)">
                  <Avatar :name="row.p.name" size="sm" />
                  <span class="min-w-0 flex-1">
                    <span :class="['block truncate', row.me ? 'font-semibold text-brand-700' : isOn(row.p.id) ? 'font-semibold text-ink' : 'text-ink-2']">{{ row.me ? meLabel : row.p.name }}</span>
                    <span v-if="row.me || subOf(row.p)" class="block truncate text-xs text-ink-3">{{ row.me ? row.p.name : subOf(row.p) }}</span>
                  </span>
                  <Icon v-if="isOn(row.p.id)" name="check" class="!size-4 shrink-0 text-brand-600" />
                </div>
              </div>
            </div>
            <div v-if="!flat.length" data-state="empty" class="px-3 py-5 text-center text-[13px] text-ink-3">
              <template v-if="q">No people match "<b class="font-semibold text-ink [overflow-wrap:anywhere]">{{ q }}</b>"</template><template v-else>No people to pick from</template>
            </div>
          </div>
          <div v-if="multiple && max != null" data-count :class="['border-t border-line bg-surface-2 px-3 py-2 text-[12px]', full ? 'font-medium text-amber-700 dark:text-amber-300' : 'text-ink-3']">
            {{ ids.length }} of {{ max }} picked<template v-if="full">. Remove someone to add another.</template>
          </div>
          <span class="sr-only" aria-live="polite">{{ flat.length }} {{ flat.length === 1 ? 'person' : 'people' }}</span>
        </div>
      </Transition>
    </Teleport>
  </template>
</template>
