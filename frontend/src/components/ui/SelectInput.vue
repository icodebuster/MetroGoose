<script setup>
defineOptions({ inheritAttrs: false })
/**
 * Searchable single-select (combobox).
 * <SelectInput v-model="type" :options="['Expo','M & E','Shared Services']" placeholder="Select division..." icon="folder" />
 * options: strings or [{ label, value, sub?, icon? }]. Static display: <SelectInput value="Australia" :options="[...]" />.
 * Type to filter, arrow keys to move, Enter to pick, Esc to close. `clearable` adds a clear button. `error` draws a red border.
 */
import { computed, nextTick, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'

const props = defineProps({
  value: [String, Number], options: { type: Array, default: () => [] }, placeholder: { type: String, default: 'Select...' },
  icon: String, disabled: Boolean, error: Boolean, size: String, width: String, clearable: Boolean, noZoom: Boolean, searchPlaceholder: { type: String, default: 'Search...' },
})
const model = defineModel({ type: [String, Number] })
const cur = ref(model.value ?? props.value ?? '')
watch(() => props.value, (v) => (cur.value = v ?? ''))
watch(model, (v) => { if ((v ?? '') !== cur.value) cur.value = v ?? '' })

const opts = computed(() => {
  const o = props.options.map((x) => (typeof x === 'object' ? { ...x, value: x.value ?? x.label } : { label: String(x), value: x }))
  if (cur.value !== '' && !o.some((x) => x.value === cur.value)) o.unshift({ label: String(cur.value), value: cur.value })
  return o
})
const selected = computed(() => opts.value.find((o) => o.value === cur.value))

const { open, trigger, panel, style, show, hide } = usePopover({ noZoom: props.noZoom })
const q = ref('')
const hi = ref(0)
const search = ref(null)
const list = ref(null)
const filtered = computed(() => {
  const t = q.value.trim().toLowerCase()
  return t ? opts.value.filter((o) => `${o.label} ${o.sub || ''}`.toLowerCase().includes(t)) : opts.value
})
watch(q, () => (hi.value = 0))

async function openMenu() {
  if (props.disabled || open.value) return
  q.value = ''
  hi.value = Math.max(0, filtered.value.findIndex((o) => o.value === cur.value))
  await show()
  search.value?.focus()
  scrollHi()
}
function pick(o) { cur.value = o.value; model.value = o.value; hide(); trigger.value?.focus() }
function clear() { cur.value = ''; model.value = '' }
function scrollHi() { nextTick(() => list.value?.querySelector('[data-hi="true"]')?.scrollIntoView({ block: 'nearest' })) }
function onKey(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); hi.value = Math.min(filtered.value.length - 1, hi.value + 1); scrollHi() }
  else if (e.key === 'ArrowUp') { e.preventDefault(); hi.value = Math.max(0, hi.value - 1); scrollHi() }
  else if (e.key === 'Enter') { e.preventDefault(); const o = filtered.value[hi.value]; if (o) pick(o) }
  else if (e.key === 'Escape' || e.key === 'Tab') { hide(); if (e.key === 'Escape') trigger.value?.focus() }
}
function onTriggerKey(e) {
  if (['ArrowDown', 'Enter', ' '].includes(e.key)) { e.preventDefault(); openMenu() }
  else if (e.key.length === 1 && !e.metaKey && !e.ctrlKey) { openMenu().then?.(() => (q.value = e.key)); q.value = e.key }
}
</script>
<template>
  <button ref="trigger" type="button" v-bind="$attrs" :disabled="disabled" @click="open ? hide() : openMenu()" @keydown="onTriggerKey"
    :class="[INPUT_SHELL, shellSize(size), 'relative cursor-pointer text-left', open ? 'border-brand-500 focus-ring' : error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', disabled && '!cursor-not-allowed !bg-surface-2 !shadow-none dark:text-ink-3']"
    :style="width && { width }" aria-haspopup="listbox" :aria-expanded="open">
    <Icon v-if="selected?.icon || icon" :name="selected?.icon || icon" />
    <span :class="['min-w-0 flex-1 truncate', !selected && 'text-ink-4']">{{ selected ? selected.label : placeholder }}</span>
    <span v-if="clearable && selected" role="button" tabindex="-1" class="grid size-5 place-items-center rounded text-ink-4 hover:bg-surface-3 hover:text-ink [&_svg]:!size-3.5" @click.stop="clear"><Icon name="x" /></span>
    <Icon name="chevrons-up-down" :class="['!size-4 transition-transform', open && 'text-brand-600']" />
  </button>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface shadow-lg" role="listbox">
        <div class="flex items-center gap-2 border-b border-line px-3 py-2 text-ink-4 [&_svg]:size-4">
          <Icon name="search" />
          <input ref="search" v-model="q" :placeholder="searchPlaceholder" class="min-w-0 flex-1 bg-transparent py-1 text-sm text-ink outline-none placeholder:text-ink-4" @keydown="onKey" />
          <span class="text-[11px] font-semibold">{{ filtered.length }}</span>
        </div>
        <div ref="list" class="max-h-64 overflow-y-auto p-1.5">
          <button v-for="(o, i) in filtered" :key="o.value" type="button" :data-hi="i === hi" @click="pick(o)" @mousemove="hi = i"
            :class="['flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13.5px]', i === hi ? 'bg-surface-3' : '', o.value === cur ? 'font-semibold text-ink' : 'text-ink-2']">
            <Icon v-if="o.icon" :name="o.icon" class="!size-4 text-ink-3" />
            <span class="min-w-0 flex-1"><span class="block truncate">{{ o.label }}</span><span v-if="o.sub" class="block truncate text-xs font-normal text-ink-3">{{ o.sub }}</span></span>
            <Icon v-if="o.value === cur" name="check" class="!size-4 text-brand-600" />
          </button>
          <div v-if="!filtered.length" class="px-3 py-6 text-center text-[13px] text-ink-3">No matches for "{{ q }}"</div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
