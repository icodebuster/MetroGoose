<script setup>
/**
 * Collapsible sections. Holds <AccordionItem>s and decides which are open.
 * <Accordion v-model="open" multiple variant="separated">
 *   <AccordionItem value="specs" title="Stand specifications" sub="6 x 9 m, island" icon="ruler">...</AccordionItem>
 * </Accordion>
 * v-model: array of the open item values (single mode keeps at most one). Leave it off to manage state locally.
 * multiple: several items open at once. variant: bordered (default, a card) | flush (inside <Card flush>) | separated (one card per item).
 * Keyboard: Tab to a header, Enter or Space toggles, Up / Down / Home / End move between headers.
 */
import { provide, ref } from 'vue'
const props = defineProps({ multiple: Boolean, variant: { type: String, default: 'bordered' } })
const model = defineModel({ type: Array, default: () => [] })
const root = ref(null)
function toggle(v) {
  const open = model.value.includes(v)
  model.value = open ? model.value.filter((x) => x !== v) : props.multiple ? [...model.value, v] : [v]
}
provide('accordion', { isOpen: (v) => model.value.includes(v), toggle, variant: () => props.variant })

function onKey(e) {
  if (!['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key) || !e.target.matches?.('[data-acc-head]')) return
  // Only this accordion's headers (not those of an accordion nested in a panel), skipping disabled ones.
  const heads = [...root.value.querySelectorAll('[data-acc-head]')].filter((h) => h.closest('[data-accordion]') === root.value && !h.disabled)
  const i = heads.indexOf(e.target)
  if (i < 0) return
  e.preventDefault()
  const n = heads.length
  const j = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (i + (e.key === 'ArrowDown' ? 1 : -1) + n) % n
  heads[j].focus()
}
const ROOT = {
  bordered: 'overflow-hidden rounded-xl border border-line bg-surface shadow-xs divide-y divide-line',
  flush: 'border-t border-line divide-y divide-line',
  separated: 'flex flex-col gap-2',
}
</script>
<template>
  <div ref="root" data-accordion :class="ROOT[variant] || ROOT.bordered" @keydown="onKey"><slot /></div>
</template>
