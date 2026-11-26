<script setup>
/**
 * Short hint shown on hover and keyboard focus, after a delay.
 * <Tooltip text="Copy the project code"><Btn icon="copy" title="Copy" /></Tooltip>
 * <Tooltip placement="right"><template #content><b>3 tasks overdue</b><br />Oldest: rigging plan</template><Badge tone="red">3 overdue</Badge></Tooltip>
 * placement: top (default) | bottom | left | right. Flips to the opposite side when there is no room, and is kept inside the viewport.
 * delay: ms before it shows (default 300). Esc, a click or leaving the trigger hides it.
 * The first focusable element in the slot gets aria-describedby pointing at the bubble, and its native title is
 * dropped (kept as aria-label) so the browser does not show a second tooltip.
 * Wrap disabled buttons too: the wrapper span still receives the hover.
 */
import { nextTick, onBeforeUnmount, onMounted, ref, useId, useSlots } from 'vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({ text: String, placement: { type: String, default: 'top' }, delay: { type: Number, default: 300 }, disabled: Boolean })
const slots = useSlots()
const id = 'tip-' + useId()
const wrap = ref(null)
const bubble = ref(null)
const open = ref(false)
const side = ref(props.placement)
const pos = ref({ left: '0px', top: '0px' })
const arrow = ref({})
let timer = null
let pressed = false // a click on the trigger hides the tip until the pointer leaves

const target = () => wrap.value?.querySelector('button, a[href], input, select, textarea, [tabindex]') || wrap.value?.firstElementChild || wrap.value
function describe() {
  const el = target()
  if (!el || el === wrap.value) return
  el.setAttribute('aria-describedby', id)
  // A native title (icon-only <Btn title>) would show a second, browser tooltip: keep it as the accessible name only.
  if (el.hasAttribute('title')) { if (!el.getAttribute('aria-label')) el.setAttribute('aria-label', el.title); el.removeAttribute('title') }
}

const OPP = { top: 'bottom', bottom: 'top', left: 'right', right: 'left' }
const GAP = 8
function place() {
  const el = target(), b = bubble.value
  if (!el || !b) return
  // Rects and the viewport in CSS px of the zoomed page (same approach as usePopover).
  const z = currentZoom()
  const t = el.getBoundingClientRect(), bb = b.getBoundingClientRect()
  const r = { left: t.left / z, right: t.right / z, top: t.top / z, bottom: t.bottom / z, width: t.width / z, height: t.height / z }
  const w = bb.width / z, h = bb.height / z
  const vw = window.innerWidth / z, vh = window.innerHeight / z
  const room = { top: r.top - GAP, bottom: vh - r.bottom - GAP, left: r.left - GAP, right: vw - r.right - GAP }
  const need = (s) => (s === 'top' || s === 'bottom' ? h : w) + 8
  let s = props.placement in OPP ? props.placement : 'top'
  if (room[s] < need(s) && room[OPP[s]] > room[s]) s = OPP[s]
  side.value = s
  const clamp = (v, min, max) => Math.max(min, Math.min(v, max))
  let left, top
  if (s === 'top' || s === 'bottom') {
    left = clamp(r.left + r.width / 2 - w / 2, 8, vw - w - 8)
    top = s === 'top' ? r.top - h - GAP : r.bottom + GAP
    arrow.value = { left: clamp(r.left + r.width / 2 - left, 10, w - 10) + 'px' }
  } else {
    top = clamp(r.top + r.height / 2 - h / 2, 8, vh - h - 8)
    left = s === 'left' ? r.left - w - GAP : r.right + GAP
    arrow.value = { top: clamp(r.top + r.height / 2 - top, 8, h - 8) + 'px' }
  }
  pos.value = { left: left + 'px', top: top + 'px' }
}
function onKey(e) { if (e.key === 'Escape' && open.value) hide() }
async function reveal() {
  open.value = true
  describe()
  await nextTick()
  place()
  document.addEventListener('keydown', onKey, true)
  window.addEventListener('scroll', place, true)
  window.addEventListener('resize', place)
}
function show() {
  if (props.disabled || pressed || open.value || (!props.text && !slots.content)) return
  clearTimeout(timer)
  timer = setTimeout(reveal, props.delay)
}
function hide() {
  clearTimeout(timer)
  open.value = false
  document.removeEventListener('keydown', onKey, true)
  window.removeEventListener('scroll', place, true)
  window.removeEventListener('resize', place)
}
function onFocusOut(e) { if (!wrap.value?.contains(e.relatedTarget)) hide() }
function onPress() { pressed = true; hide() }
function onLeave() { pressed = false; hide() }
onMounted(describe)
onBeforeUnmount(hide)
const ARROW = { top: 'bottom-[-4px] -translate-x-1/2', bottom: 'top-[-4px] -translate-x-1/2', left: 'right-[-4px] -translate-y-1/2', right: 'left-[-4px] -translate-y-1/2' }
</script>
<template>
  <span ref="wrap" class="inline-flex max-w-full" @pointerenter="show" @pointerleave="onLeave" @focusin="show" @focusout="onFocusOut" @pointerdown="onPress">
    <slot />
    <Teleport to="body">
      <!-- Kept in the DOM while hidden so aria-describedby always resolves. -->
      <div v-show="open" :id="id" ref="bubble" role="tooltip" :data-side="side" :style="pos"
        class="pointer-events-none fixed z-[90] max-w-[min(280px,calc(100vw/var(--z)-16px))] rounded-md bg-ink px-2 py-1 text-[12px] font-medium leading-[17px] text-surface shadow-md">
        <slot name="content">{{ text }}</slot>
        <i :class="['absolute size-2 rotate-45 bg-ink', ARROW[side]]" :style="arrow" />
      </div>
    </Teleport>
  </span>
</template>
