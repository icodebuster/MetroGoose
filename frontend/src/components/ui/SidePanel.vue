<script setup>
/**
 * A panel docked beside a page: a header with an icon, a title and a close button, an optional intro line, a scrolling body and a footer.
 * It is what a SideRail tool opens, and it also works alone as an inspector.
 * <SidePanel title="History" icon="history" sub="Every change to this quote, newest first." @close="tool = null">
 *   ...<template #footer><Btn variant="primary">Save</Btn></template>
 * </SidePanel>
 * title, icon, sub (the line under the header). width: a CSS width; without it the panel fills its container (RailLayout sizes it).
 * flush: no padding around the body, for lists and tables that run edge to edge. side: right (default) | left, which decides the border.
 * closable (default on): shows the x, and Esc inside the panel closes it too. Both emit `close`; the parent hides the panel.
 * open (default true): hide the panel with :open="false" and it slides away; show it and it slides back. A panel with a width
 *   eases its neighbours aside as it travels. animate="false" turns the slide off (RailLayout does, because it slides the panel itself).
 * Slots: default, #title, #sub, #actions (buttons in the header, before the x), #footer.
 * It is an <aside> named by its title and it does not dim the page. For a task that must be finished or cancelled first, use a Drawer.
 * Exposes focus(), which moves focus to the panel so keyboard users land in it when it opens.
 */
import { computed, ref, useId } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  title: String,
  icon: String,
  sub: String,
  width: String,
  flush: Boolean,
  side: { type: String, default: 'right' },
  closable: { type: Boolean, default: true },
  open: { type: Boolean, default: true },
  animate: { type: Boolean, default: true },
})
const emit = defineEmits(['close'])
// The root is a <Transition>, which renders nothing while the panel is closed, so class, id and style are passed to the <aside> by hand.
defineOptions({ inheritAttrs: false })
const uid = 'side-panel-' + useId()
const root = ref(null)
function onEsc(e) {
  if (!props.closable || e.defaultPrevented) return
  e.stopPropagation()
  emit('close')
}
defineExpose({ focus: () => root.value?.focus({ preventScroll: true }) })
// With a width the panel is docked beside something: its width eases to and from 0 so the neighbour moves aside smoothly, and the
// content keeps its full width (min-width) so nothing re-wraps on the way. Without one it fills its box and is carried in by a transform.
const T = computed(() => (props.width
  ? { from: '!w-0', active: 'transition-[width] duration-200 ease-out motion-reduce:transition-none' }
  : { from: props.side === 'left' ? '-translate-x-full' : 'translate-x-full', active: 'transition-transform duration-200 ease-out motion-reduce:transition-none' }))
</script>
<template>
  <Transition appear :css="animate" :enter-from-class="T.from" :enter-active-class="T.active" :leave-to-class="T.from" :leave-active-class="T.active">
  <aside v-if="open" v-bind="$attrs" ref="root" tabindex="-1" :aria-labelledby="uid" :style="width && { width }" @keydown.esc="onEsc"
    :class="['h-full min-h-0 min-w-0 bg-surface outline-none', width ? 'shrink-0 overflow-hidden' : 'w-full', side === 'left' ? 'border-r border-line' : 'border-l border-line']">
    <div class="flex h-full min-h-0 flex-col" :style="width && { minWidth: `calc(${width} - 1px)` }">
    <header class="flex min-h-[56px] shrink-0 items-center gap-3 border-b border-line px-4 py-2.5">
      <span v-if="icon" class="grid size-8 shrink-0 place-items-center rounded-lg bg-surface-3 text-ink-2 [&_svg]:size-[17px]"><Icon :name="icon" /></span>
      <h2 :id="uid" class="min-w-0 flex-1 truncate text-[16px] font-semibold leading-6 text-ink"><slot name="title">{{ title }}</slot></h2>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-1"><slot name="actions" /></div>
      <Btn v-if="closable" variant="ghost" size="sm" icon="x" :title="`Close ${title || 'panel'}`" class="-mr-1.5 shrink-0" @click="emit('close')" />
    </header>
    <p v-if="sub || $slots.sub" class="shrink-0 border-b border-line bg-surface-2 px-4 py-2.5 text-[13px] leading-[18px] text-ink-3"><slot name="sub">{{ sub }}</slot></p>
    <div :class="['min-h-0 flex-1 overflow-y-auto scrollbar-thin', flush ? '' : 'p-4']"><slot /></div>
    <footer v-if="$slots.footer" class="flex shrink-0 flex-wrap items-center gap-2 border-t border-line bg-surface-2 px-4 py-3"><slot name="footer" /></footer>
    </div>
  </aside>
  </Transition>
</template>
