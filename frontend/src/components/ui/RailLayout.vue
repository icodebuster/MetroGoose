<script setup>
/**
 * A page with a tool rail down its edge: the page content, the open tool's panel beside it, and the rail.
 * <RailLayout v-model="tool" :items="tools" height="640px">
 *   the page content
 *   <template #history="{ close }">the History panel</template>
 *   <template #payment-footer><Btn variant="primary">Save schedule</Btn></template>
 * </RailLayout>
 * v-model: the key of the open tool, or null. Pressing the open tool again, the x or Esc closes it.
 * items: as SideRail ({ key, label, icon, badge, badgeTone, alert, title, disabled, to }), plus per panel: sub (its intro line),
 *   flush (no body padding) and panelTitle (when the panel's heading should differ from the short rail label).
 * Slots: default (the page). For each tool, the slot named by its key is its panel body; #<key>-actions adds header buttons and
 *   #<key>-footer a footer. Each receives { item, close }. A tool with no panel slot and no `to` only emits `select`, for a tool
 *   that does something else (print, open a dialog).
 * panel-width: CSS width of the panel (default 416px). side: right (default) | left. label: accessible name of the rail.
 * height: CSS height of the whole layout (default 100%, so give the parent a height). The page and the panel scroll separately inside it.
 * mode: auto (default) | push | overlay. push: the panel takes room from the page. overlay: it slides over the page, which is dimmed.
 *   auto pushes while the page keeps at least `min-content` px (default 480) and overlays when it would not.
 * Under 640px of width the rail shows icons only and the panel covers the page.
 * The panel slides out from the rail and back: in push mode the page is eased aside as it comes, in overlay mode it travels over
 *   the dimmed page. With reduced motion switched on it simply appears.
 * keep-alive (default on): a panel keeps its state (scroll, typed text) after it is closed. storage-key: remembers the open tool in this browser.
 * Opening a tool moves focus into its panel; closing returns it to the tool's button. Emits open (key), close (key) and select (item).
 */
import { computed, nextTick, onMounted, reactive, ref, useId, useSlots, watch } from 'vue'
import SideRail from './SideRail.vue'
import SidePanel from './SidePanel.vue'
import { useWidth } from '@/lib/charts'
const props = defineProps({
  items: { type: Array, required: true },
  panelWidth: { type: String, default: '416px' },
  side: { type: String, default: 'right' },
  height: { type: String, default: '100%' },
  mode: { type: String, default: 'auto' },
  minContent: { type: Number, default: 480 },
  keepAlive: { type: Boolean, default: true },
  storageKey: String,
  label: { type: String, default: 'Tools' },
})
const model = defineModel({ type: [String, Number], default: null })
const emit = defineEmits(['open', 'close', 'select'])
const slots = useSlots()
const uid = 'rail-' + useId()
const { el, width } = useWidth(1200)
const root = el

const tools = computed(() => props.items.filter((it) => it && it !== '-'))
const hasPanel = (key) => key != null && !!slots[key]
const panels = computed(() => tools.value.filter((it) => hasPanel(it.key)))
const open = computed(() => (hasPanel(model.value) ? model.value : null))
// Panels are created the first time they open and then kept, so a half-written note survives closing the panel.
const made = reactive(new Set())
watch(open, (k) => { if (k != null) made.add(k) }, { immediate: true })
// The panel being shown stays on screen while its wrapper slides shut, so `shown` trails `open` until the slide has finished.
const shown = ref(null)
watch(open, (k) => { if (k != null) shown.value = k }, { immediate: true })
const live = computed(() => (props.keepAlive ? panels.value.filter((it) => made.has(it.key)) : panels.value.filter((it) => it.key === shown.value)))

const compact = computed(() => width.value < 640)
const panelPx = computed(() => parseFloat(props.panelWidth) || 416)
const overlay = computed(() => props.mode === 'overlay' || compact.value || (props.mode !== 'push' && width.value - (compact.value ? 52 : 76) - panelPx.value < props.minContent))

/* ---- storage ---- */
const KEY = computed(() => (props.storageKey ? `metrogoose.rail.${props.storageKey}` : null))
onMounted(() => {
  if (!KEY.value || model.value != null) return
  try { const k = localStorage.getItem(KEY.value); if (k && hasPanel(k)) model.value = k } catch { /* storage unavailable */ }
})
watch(model, (k) => { if (KEY.value) try { k == null ? localStorage.removeItem(KEY.value) : localStorage.setItem(KEY.value, String(k)) } catch { /* storage unavailable */ } })

/* ---- opening and closing ---- */
const panelRefs = {}
const railButton = (key) => root.value?.querySelector(`[data-rail-key="${key}"]`)
function pick(key) {
  // The rail asks to open `key`, or to close (null) when the open tool is pressed again.
  if (key != null && !hasPanel(key)) return // a tool without a panel: `select` has already said so
  const was = open.value
  model.value = key
  if (key != null) { emit('open', key); nextTick(() => panelRefs[key]?.focus()) } else if (was != null) emit('close', was)
}
function close(refocus = true) {
  const was = open.value
  if (was == null) return
  model.value = null
  emit('close', was)
  if (refocus) nextTick(() => railButton(was)?.focus())
}
const title = (it) => it.panelTitle || it.label

/* ---- the slide ---- */
// Push: the wrapper's width eases between 0 and the panel width, moving the page aside, while the panel inside keeps its full
// width and rides the wrapper's outer edge, so it travels out from under the rail instead of being unveiled in place.
// Overlay: the panel is carried across with a transform. Both are switched off by the reduced-motion setting.
const SLIDE = {
  push: { from: '!w-0', enter: 'transition-[width] duration-200 ease-out motion-reduce:transition-none', leave: 'transition-[width] duration-200 ease-in motion-reduce:transition-none' },
  right: { from: 'translate-x-full', enter: 'transition-transform duration-200 ease-out motion-reduce:transition-none', leave: 'transition-transform duration-200 ease-in motion-reduce:transition-none' },
  left: { from: '-translate-x-full', enter: 'transition-transform duration-200 ease-out motion-reduce:transition-none', leave: 'transition-transform duration-200 ease-in motion-reduce:transition-none' },
}
const slide = computed(() => (overlay.value ? SLIDE[props.side === 'left' ? 'left' : 'right'] : SLIDE.push))
function afterLeave() { if (open.value == null) shown.value = null }
</script>
<template>
  <div ref="el" :class="['flex min-h-0 w-full min-w-0 overflow-hidden', side === 'left' && 'flex-row-reverse']" :style="{ height }">
    <!-- overflow-hidden: a panel sliding in overlay mode is clipped at the rail, so it comes from under the rail and never over it. -->
    <div :class="['relative flex min-h-0 min-w-0 flex-1 overflow-hidden', side === 'left' && 'flex-row-reverse']">
      <div class="min-h-0 min-w-0 flex-1 overflow-auto scrollbar-thin" :inert="overlay && open != null ? true : undefined"><slot /></div>
      <!-- Overlay mode: the page is dimmed and a click on it closes the panel. -->
      <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-150 motion-reduce:transition-none">
        <div v-if="overlay && open != null" data-rail-scrim class="absolute inset-0 z-[4] bg-[rgba(16,24,40,.32)] dark:bg-black/55" @click="close()" />
      </Transition>
      <Transition :enter-from-class="slide.from" :enter-active-class="slide.enter" :leave-to-class="slide.from" :leave-active-class="slide.leave" @after-leave="afterLeave">
        <div v-show="open != null" :data-rail-mode="overlay ? 'overlay' : 'push'"
          :class="['min-h-0', overlay ? ['absolute inset-y-0 z-[5] max-w-full shadow-xl', side === 'left' ? 'left-0' : 'right-0'] : 'relative shrink-0 overflow-hidden']"
          :style="{ width: overlay ? `min(${panelWidth}, 100%)` : panelWidth }">
          <div :class="['absolute inset-y-0', side === 'left' ? 'right-0' : 'left-0']" :style="{ width: overlay ? '100%' : panelWidth }">
            <template v-for="it in live" :key="it.key">
              <SidePanel v-show="shown === it.key" :id="`${uid}-${it.key}`" :ref="(c) => { panelRefs[it.key] = c }" :title="title(it)" :icon="it.icon" :sub="it.sub" :flush="it.flush" :side="side" :animate="false" @close="close()">
                <template v-if="$slots[`${it.key}-actions`]" #actions><slot :name="`${it.key}-actions`" :item="it" :close="close" /></template>
                <slot :name="it.key" :item="it" :close="close" />
                <template v-if="$slots[`${it.key}-footer`]" #footer><slot :name="`${it.key}-footer`" :item="it" :close="close" /></template>
              </SidePanel>
            </template>
          </div>
        </div>
      </Transition>
    </div>
    <SideRail :model-value="open" :items="items" :compact="compact" :side="side" :label="label" :controls="uid" @update:model-value="pick" @select="(it) => emit('select', it)" />
  </div>
</template>
