<script setup>
/**
 * Click-to-open panel anchored to a trigger, for filters, quick forms and extra info.
 * <Popover title="Filter projects" width="320px" closable>
 *   <template #trigger="{ open }"><Btn icon="filter">Filters</Btn></template>
 *   <template #default="{ close }">...<Btn variant="primary" @click="close">Apply</Btn></template>
 *   <template #footer="{ close }">...</template>
 * </Popover>
 * Without #trigger it renders a button from `label` and `icon`. The trigger's first button gets aria-expanded and aria-controls.
 * align: left (default) | right. width: CSS width of the panel (kept inside the viewport). closable: x button in the header.
 * flush: no padding around the body (lists). v-model:open to open or close it from outside.
 * Esc and clicks outside close it; clicks inside other floating panels (a select menu, a date picker) keep it open.
 */
import { nextTick, onMounted, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import { usePopover } from './usePopover'
const props = defineProps({
  title: String,
  sub: String,
  label: { type: String, default: 'Open' },
  icon: String,
  align: { type: String, default: 'left' },
  width: { type: String, default: '320px' },
  closable: Boolean,
  flush: Boolean,
})
const model = defineModel('open', { type: Boolean, default: false })
const id = 'pop-' + useId()
const { open, trigger, panel, style, show, hide, toggle } = usePopover({ align: props.align, fit: true, maxHeight: 360 })

// usePopover closes on any pointerdown outside `panel`. Nested floating panels (SelectInput, DateInput, Dropdown)
// are teleported to <body> outside #app, so a pick inside one of them must not close this popover.
const panelEl = ref(null)
const inLayer = (t) => { const app = document.getElementById('app'); return !!(t?.isConnected && app && !app.contains(t)) }
watch(panelEl, (el) => {
  panel.value = el && { contains: (t) => el.contains(t) || inLayer(t), getBoundingClientRect: () => el.getBoundingClientRect() }
})

const triggerEl = () => trigger.value?.querySelector('button, a[href], [tabindex]') || trigger.value
function aria() {
  const el = triggerEl()
  if (!el || el === trigger.value) return
  el.setAttribute('aria-expanded', String(open.value))
  el.setAttribute('aria-haspopup', 'dialog')
  el.setAttribute('aria-controls', id)
}
function focusTrigger() { triggerEl()?.focus?.() }
function close() { hide(); focusTrigger() }
watch(open, async (v) => {
  model.value = v
  aria()
  if (v) {
    await nextTick()
    const first = panelEl.value?.querySelector('[autofocus], input, textarea, select')
    ;(first || panelEl.value)?.focus({ preventScroll: true })
  } else if (panelEl.value?.contains(document.activeElement)) {
    // Closed with focus inside (Esc, the close button): the panel is about to be removed, so hand focus back to the trigger.
    // A click outside still moves focus to whatever was clicked, because the browser does that after this runs.
    nextTick(focusTrigger)
  }
})
watch(model, (v) => { if (v !== open.value) v ? show() : hide() })
onMounted(() => { aria(); if (model.value) show() })
</script>
<template>
  <span ref="trigger" class="relative inline-flex" @click="toggle">
    <slot name="trigger" :open="open" :close="close">
      <Btn :icon="icon" icon-right="chevron-down">{{ label }}</Btn>
    </slot>
    <Teleport to="body">
      <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
        <div v-if="open" :id="id" ref="panelEl" role="dialog" :aria-label="title || label" tabindex="-1" :style="[style, { width }]"
          class="z-[80] flex max-h-[calc(var(--vh)-32px)] max-w-[calc(100vw/var(--z)-16px)] flex-col overflow-hidden rounded-xl border border-line bg-surface text-[13.5px] text-ink-2 shadow-lg outline-none">
          <header v-if="title || closable" class="flex shrink-0 items-start gap-2 border-b border-line py-2.5 pl-4 pr-2">
            <div class="min-w-0 flex-1 py-1">
              <h3 class="text-[13.5px] font-semibold leading-5 text-ink">{{ title }}</h3>
              <p v-if="sub" class="text-[12.5px] leading-[18px] text-ink-3">{{ sub }}</p>
            </div>
            <Btn v-if="closable" size="sm" variant="ghost" icon="x" title="Close" @click="close" />
          </header>
          <div :class="['min-h-0 flex-1 overflow-y-auto', !flush && 'p-4']"><slot :close="close" /></div>
          <footer v-if="$slots.footer" class="flex shrink-0 items-center gap-2 border-t border-line bg-surface-2 px-4 py-3"><slot name="footer" :close="close" /></footer>
        </div>
      </Transition>
    </Teleport>
  </span>
</template>
