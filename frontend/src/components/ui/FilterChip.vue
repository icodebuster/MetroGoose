<script setup>
/** A dropdown filter chip bound to one useTable() filter. <FilterChip :table="t" name="stage" icon="filter" />
 *  Several values can be ticked (the filter value becomes an array; a row matches any of them).
 *  Give the filter definition `single: true` for one-value filters (year, period...). */
import { computed } from 'vue'
import { usePopover } from './usePopover'
const props = defineProps({ table: { type: Object, required: true }, name: { type: String, required: true }, icon: String })
const def = computed(() => props.table.cfg.filters[props.name])
const options = computed(() => (typeof def.value.options === 'function' ? def.value.options() : def.value.options).map((o) => (typeof o === 'object' ? o : { label: String(o), value: o })))
const raw = computed(() => props.table.filters[props.name])
const selected = computed(() => (raw.value == null || raw.value === '' ? [] : Array.isArray(raw.value) ? raw.value : [raw.value]))
const isOn = (v) => selected.value.includes(v)
const label = computed(() => {
  const names = selected.value.map((v) => options.value.find((o) => o.value === v)?.label ?? v)
  return names.length <= 2 ? names.join(', ') : `${names[0]} +${names.length - 1}`
})
const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 220 })
function set(val) { props.table.filters[props.name] = val; props.table.page.value = 1 }
function toggle(v) {
  if (def.value.single) { set(isOn(v) ? null : v); hide(); return }
  const next = isOn(v) ? selected.value.filter((x) => x !== v) : [...selected.value, v]
  set(next.length ? next : null)
}
function clear(e) { e?.stopPropagation?.(); e?.preventDefault?.(); set(null); hide() }
</script>
<template>
  <span ref="trigger" class="inline-flex">
    <Chip :icon="icon || 'filter'" :active="selected.length > 0" @click="open ? hide() : show()">{{ def.label }}<template v-if="selected.length"><span class="text-brand-600/60">·</span><span class="font-semibold">{{ label }}</span></template>
      <Icon v-if="!selected.length" name="chevron-down" class="text-ink-4" /><span v-else role="button" title="Clear" class="-my-1 -mr-1.5 grid size-6 place-items-center rounded-full hover:bg-brand-100 [&_svg]:!size-3.5" @pointerdown.stop @click.stop.prevent="clear"><Icon name="x" /></span>
    </Chip>
  </span>
  <Teleport to="body">
    <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface shadow-lg">
      <div v-if="!def.single" class="flex items-center border-b border-line py-1.5 pl-3 pr-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-4">{{ def.label }}<span class="flex-1" /><span class="normal-case tracking-normal text-ink-4">{{ selected.length ? `${selected.length} picked` : 'pick one or more' }}</span></div>
      <div class="max-h-72 overflow-y-auto p-1.5">
        <button v-if="def.single" type="button" class="flex w-full items-center rounded-lg px-2.5 py-2 text-left text-[13.5px] text-ink-3 hover:bg-surface-3" @click="clear()">Any {{ def.label.toLowerCase() }}</button>
        <button v-for="o in options" :key="o.value" type="button" :role="def.single ? undefined : 'checkbox'" :aria-checked="def.single ? undefined : isOn(o.value)" :class="['flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13.5px] hover:bg-surface-3', isOn(o.value) ? 'font-semibold text-ink' : 'text-ink-2']" @click="toggle(o.value)">
          <span v-if="!def.single" aria-hidden="true" :class="['inline-grid size-4 shrink-0 place-items-center rounded border-[1.5px] [&_svg]:size-3', isOn(o.value) ? 'border-brand-500 bg-brand-500 text-on-brand' : 'border-line-strong bg-surface']"><Icon v-if="isOn(o.value)" name="check" /></span>
          <span class="flex-1">{{ o.label }}</span><span v-if="o.sub" class="text-[12px] text-ink-4">{{ o.sub }}</span>
          <Icon v-if="def.single && isOn(o.value)" name="check" class="!size-4 text-brand-600" />
        </button>
      </div>
      <div v-if="!def.single" class="flex items-center gap-3 border-t border-line bg-surface-2 px-3 py-2">
        <button type="button" class="text-[12.5px] font-medium text-ink-3 hover:text-ink disabled:opacity-40" :disabled="!selected.length" @click="clear()">Clear</button>
        <span class="flex-1" />
        <Btn size="sm" variant="primary" @click="hide()">Done</Btn>
      </div>
    </div>
  </Teleport>
</template>
