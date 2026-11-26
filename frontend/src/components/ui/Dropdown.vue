<script setup>
/** Button that toggles a MenuList. Give it a #trigger slot to use your own trigger element.
 * <Dropdown :items="[{ label, icon, to | click, kbd }]" icon="more" title="More actions" align="right" />
 * Icon-only triggers are titled "More actions" unless you pass a title; with a `label` the visible text is the name.
 * The menu is teleported to <body> and opens upward when there is no room below (drawer and modal footers).
 * Items are MenuList's: `kbd` gives a row a keyboard shortcut that is printed on it and works while the menu is open, `children` a submenu.
 * Keys: Enter, Space or the down arrow on the button opens the menu on its first row (the up arrow on its last). Opened with the pointer,
 *   no row is lit but the arrows and the shortcuts work. Esc, Tab or picking a row closes it and puts focus back on the button. */
import { computed, onMounted, ref, watch } from 'vue'
import Btn from './Btn.vue'
import MenuList from './MenuList.vue'
import { usePopover } from './usePopover'
const props = defineProps({ items: { type: Array, required: true }, icon: { type: String, default: 'more' }, label: String, title: String, align: { type: String, default: 'right' }, size: String, variant: String, open: Boolean })
const emit = defineEmits(['pick'])
const tip = computed(() => props.title ?? (props.label ? undefined : 'More actions'))
const { open: isOpen, trigger, panel, style, hide, show } = usePopover({ align: props.align, fit: true })
const triggerEl = () => trigger.value?.$el || trigger.value
// Where focus lands in the menu: on the menu itself (pointer), or on its first or last row (keyboard). false: the menu was opened by the page.
const start = ref(true)
function openMenu(where) { start.value = where; show() }
// A click with detail 0 came from the keyboard (Enter or Space on the button).
function onToggle(e) { if (isOpen.value) hide(); else openMenu(e.detail === 0 ? 'first' : true) }
function onTriggerKey(e) {
  if ((e.key !== 'ArrowDown' && e.key !== 'ArrowUp') || e.ctrlKey || e.metaKey || e.altKey) return
  e.preventDefault()
  if (!isOpen.value) openMenu(e.key === 'ArrowUp' ? 'last' : 'first')
}
// usePopover closes the menu on Esc and on a press outside. If focus was in the menu and is left with nowhere to be once the menu
// has gone, it returns to the button (a press outside moves it on to whatever was pressed, and a dialog the picked row opened keeps it).
let wasInside = false
watch(isOpen, (v) => { if (!v) wasInside = !!panel.value?.contains(document.activeElement) }, { flush: 'sync' })
watch(isOpen, (v) => {
  if (v || !wasInside) return
  wasInside = false
  const a = document.activeElement
  if (!a || a === document.body) triggerEl()?.focus?.({ preventScroll: true })
}, { flush: 'post' })
onMounted(() => { if (props.open) openMenu(false) })
</script>
<template>
  <div class="relative inline-block">
    <button v-if="$slots.trigger" ref="trigger" type="button" :title="tip" aria-haspopup="menu" :aria-expanded="isOpen" class="block" @click="onToggle" @keydown="onTriggerKey"><slot name="trigger" /></button>
    <Btn v-else ref="trigger" :icon="icon" :title="tip" :size="size" :variant="variant" :icon-right="label ? 'chevron-down' : undefined" aria-haspopup="menu" :aria-expanded="isOpen" @click="onToggle" @keydown="onTriggerKey"><template v-if="label">{{ label }}</template></Btn>
    <Teleport to="body">
      <div v-if="isOpen" ref="panel" :style="style" class="z-[80]"><MenuList :items="items" :autofocus="start" :label="tip || label" @pick="(m) => { hide(); emit('pick', m) }" @close="hide()" /></div>
    </Teleport>
  </div>
</template>
