<script setup>
defineOptions({ inheritAttrs: false })
/**
 * Searchable multi-select. <TagSelect :items="['Client']" :options="['Client','Supplier','Venue']" placeholder="Pick roles..." creatable />
 * items = initially selected (use v-model:items to read the selection). options = choices (defaults to the selected items). creatable lets you add a typed value.
 * Type to filter, arrow keys to move, Enter to toggle, Backspace removes the last tag, Esc to close.
 */
import { computed, nextTick, ref } from 'vue'
import Icon from './Icon.vue'
import { usePopover } from './usePopover'
const props = defineProps({ items: { type: Array, default: () => [] }, options: { type: Array, default: () => [] }, placeholder: { type: String, default: 'Select...' }, creatable: Boolean })
const emit = defineEmits(['update:items'])
const list = ref([...props.items])
const all = computed(() => [...new Set([...props.options, ...props.items, ...list.value])])
const { open, trigger, panel, style, show, hide } = usePopover()
const q = ref('')
const hi = ref(0)
const search = ref(null)
const filtered = computed(() => { const t = q.value.trim().toLowerCase(); return t ? all.value.filter((o) => o.toLowerCase().includes(t)) : all.value })
const canCreate = computed(() => (props.creatable || !props.options.length) && q.value.trim() && !all.value.some((o) => o.toLowerCase() === q.value.trim().toLowerCase()))
async function openMenu() { if (open.value) return; q.value = ''; hi.value = 0; await show(); search.value?.focus() }
function toggle(o) { const i = list.value.indexOf(o); i < 0 ? list.value.push(o) : list.value.splice(i, 1); emit('update:items', list.value); nextTick(() => search.value?.focus()) }
function create() { const v = q.value.trim(); if (!v) return; list.value.push(v); q.value = ''; emit('update:items', list.value) }
function onKey(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); hi.value = Math.min(filtered.value.length - 1, hi.value + 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); hi.value = Math.max(0, hi.value - 1) }
  else if (e.key === 'Enter') { e.preventDefault(); canCreate.value ? create() : filtered.value[hi.value] && toggle(filtered.value[hi.value]) }
  else if (e.key === 'Backspace' && !q.value && list.value.length) { list.value.pop(); emit('update:items', list.value) }
  else if (e.key === 'Escape' || e.key === 'Tab') hide()
}
</script>
<template>
  <div ref="trigger" tabindex="0" v-bind="$attrs" @click="openMenu" @keydown.enter.prevent="openMenu" @keydown.down.prevent="openMenu"
    :class="['flex min-h-[38px] w-full cursor-pointer flex-wrap items-center gap-1.5 rounded-lg border bg-surface px-2 py-[5px] text-sm shadow-xs outline-none', open ? 'border-brand-500 focus-ring' : 'border-line-strong']">
    <span v-for="(t, i) in list" :key="t" class="inline-flex h-6 items-center gap-1 rounded-md border border-line bg-surface-3 pl-2 pr-1.5 text-[12.5px] font-medium text-ink-2">
      {{ t }}<button type="button" class="text-ink-4 hover:text-ink [&_svg]:size-3" @click.stop="list.splice(i, 1); emit('update:items', list)"><Icon name="x" /></button>
    </span>
    <span v-if="!list.length" class="px-1 text-ink-4">{{ placeholder }}</span>
    <span class="flex-1" /><Icon name="chevrons-up-down" class="!size-4 text-ink-4" />
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface shadow-lg">
        <div class="flex items-center gap-2 border-b border-line px-3 py-2 text-ink-4 [&_svg]:size-4">
          <Icon name="search" /><input ref="search" v-model="q" placeholder="Search..." class="min-w-0 flex-1 bg-transparent py-1 text-sm text-ink outline-none placeholder:text-ink-4" @keydown="onKey" />
        </div>
        <div class="max-h-64 overflow-y-auto p-1.5">
          <button v-for="(o, i) in filtered" :key="o" type="button" @click="toggle(o)" @mousemove="hi = i"
            :class="['flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13.5px] text-ink-2', i === hi && 'bg-surface-3']">
            <span :class="['inline-grid size-4 shrink-0 place-items-center rounded border-[1.5px]', list.includes(o) ? 'border-brand-500 bg-brand-500 text-on-brand' : 'border-line-strong bg-surface']"><Icon v-if="list.includes(o)" name="check" class="!size-3" /></span>
            <span class="truncate">{{ o }}</span>
          </button>
          <button v-if="canCreate" type="button" class="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-[13.5px] font-medium text-brand-700 hover:bg-brand-50 [&_svg]:size-4" @click="create"><Icon name="plus" />Add "{{ q.trim() }}"</button>
          <div v-if="!filtered.length && !canCreate" class="px-3 py-6 text-center text-[13px] text-ink-3">No matches</div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
