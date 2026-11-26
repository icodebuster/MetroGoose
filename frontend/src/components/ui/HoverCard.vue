<script setup>
/**
 * Hover card: more about a person, company or record, shown beside its name without leaving the page.
 * <HoverCard title="Morgan Lee" sub="Account manager, Expo" avatar :rows="[['Phone', '0412 555 014'], ['Open leads', '7']]">
 *   <TextLink to="/contacts/4">Morgan Lee</TextLink>
 *   <template #actions><Btn size="sm" icon="mail">Email</Btn></template>
 * </HoverCard>
 * Wrap a link or button (or a name with tabindex="0"). Resting the pointer on it, or moving keyboard focus to it, for open-delay ms
 * (default 400) opens the card. It stays open while the pointer is over the trigger or the card, so links and buttons inside can be
 * clicked. It closes close-delay ms (default 200) after the pointer leaves, on Esc, when the page scrolls, on a click outside, and
 * after a click on a link or button inside when close-on-click is set. Only one hover card is open at a time.
 * A mouse click on the trigger belongs to the link and puts the card away. On touch the first tap opens the card and the second follows the link.
 * Keyboard: Tab on the trigger moves into an open card that has links or buttons; Tab past the last one carries on down the page and
 * Shift + Tab goes back to the trigger.
 * Content: the #content="{ data, close }" slot (padded unless flush), or the built-in layout from title, sub, avatar (true takes the
 *   initials from the title, or pass a name; square for a company), icon (a tile, for a record) and rows ([[label, value]]).
 *   #actions="{ data, close }" is a footer for buttons, with either.
 * load: an async function called the first time the card opens. A Skeleton shows until it resolves, an error line with Retry if it rejects.
 *   What it returns reaches the slots as `data`; when it is an object, its title, sub, avatar, icon and rows fill the built-in layout.
 * placement: bottom (default) | top | left | right, flipped when there is no room. align: start (default) | center | end, along the trigger.
 * width (default 300px). v-model:open. disabled: no card. label: the card's accessible name (default: the title).
 * Which one to use: Tooltip is a short hint with nothing to click. Popover is a panel the user opens with a click and works in.
 * A hover card previews what a link goes to, so everything in it must also be on that page: on touch and with a screen reader it is easy to miss.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId, useSlots, watch } from 'vue'
import Avatar from './Avatar.vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import Skeleton from './Skeleton.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  title: String,
  sub: String,
  avatar: [Boolean, String],
  square: Boolean,
  icon: String,
  rows: { type: Array, default: () => [] },
  load: Function,
  placement: { type: String, default: 'bottom' },
  align: { type: String, default: 'start' },
  openDelay: { type: Number, default: 400 },
  closeDelay: { type: Number, default: 200 },
  closeOnClick: Boolean,
  width: { type: String, default: '300px' },
  flush: Boolean,
  label: String,
  disabled: Boolean,
})
const model = defineModel('open', { type: Boolean, default: false })
const slots = useSlots()
const id = 'hc-' + useId()
const wrap = ref(null), card = ref(null), panel = ref(null)
const shown = ref(false)
const side = ref(props.placement)
const pos = ref({ left: '0px', top: '0px' })

/* ---- content: props, or whatever load() returned ---- */
const state = ref('idle') // idle | loading | ready | error
const data = ref(null)
const err = ref('')
let runId = 0
async function run() {
  const mine = ++runId
  state.value = 'loading'; err.value = ''
  try {
    const r = await props.load()
    if (mine !== runId) return
    data.value = r ?? null; state.value = 'ready'
  } catch (e) {
    if (mine !== runId) return
    err.value = (e && e.message) || 'Could not load the details.'; state.value = 'error'
  }
}
// The Retry button is about to be swapped for the skeleton: park focus on the panel first, or the card would see focus leave and close.
function retry() { panel.value?.focus({ preventScroll: true }); run() }
const view = computed(() => {
  const d = data.value && typeof data.value === 'object' && !Array.isArray(data.value) ? data.value : {}
  return { title: d.title ?? props.title, sub: d.sub ?? props.sub, avatar: d.avatar ?? props.avatar, icon: d.icon ?? props.icon, rows: d.rows ?? props.rows ?? [] }
})
const avatarName = computed(() => (view.value.avatar === true ? view.value.title : view.value.avatar) || '')
const hasContent = () => !!(slots.content || props.load || props.title || props.rows.length)

/* ---- placement: beside the trigger, flipped and kept inside the viewport, in CSS px of the zoomed page (as Tooltip and usePopover do) ---- */
const OPP = { top: 'bottom', bottom: 'top', left: 'right', right: 'left' }
const GAP = 8
function place() {
  const t = wrap.value, c = card.value
  if (!t || !c) return
  const z = currentZoom()
  const a = t.getBoundingClientRect(), b = c.getBoundingClientRect()
  const r = { left: a.left / z, right: a.right / z, top: a.top / z, bottom: a.bottom / z, width: a.width / z, height: a.height / z }
  const w = b.width / z, h = b.height / z, vw = window.innerWidth / z, vh = window.innerHeight / z
  const room = { top: r.top - GAP, bottom: vh - r.bottom - GAP, left: r.left - GAP, right: vw - r.right - GAP }
  const need = (s) => (s === 'top' || s === 'bottom' ? h : w) + 8
  let s = props.placement in OPP ? props.placement : 'bottom'
  if (room[s] < need(s) && room[OPP[s]] > room[s]) s = OPP[s]
  // No room on either side (a phone): go under or over the trigger instead.
  if ((s === 'left' || s === 'right') && room[s] < need(s)) s = room.bottom >= room.top ? 'bottom' : 'top'
  side.value = s
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi))
  const along = (start, size, len) => (props.align === 'center' ? start + size / 2 - len / 2 : props.align === 'end' ? start + size - len : start)
  let left, top
  if (s === 'top' || s === 'bottom') {
    left = clamp(along(r.left, r.width, w), 8, vw - w - 8)
    top = clamp(s === 'top' ? r.top - h - GAP : r.bottom + GAP, 8, vh - h - 8)
  } else {
    top = clamp(along(r.top, r.height, h), 8, vh - h - 8)
    left = s === 'left' ? r.left - w - GAP : r.right + GAP
  }
  pos.value = { left: left + 'px', top: top + 'px' }
}

/* ---- opening and closing ---- */
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
const EVT = 'axis-hover-card-open'
let openTimer = null, closeTimer = null, ro = null
let overTrigger = false, overCard = false
let sticky = false // opened by a tap: there is no hover to end, so only a tap elsewhere, a scroll or Esc closes it
let quiet = false // focus handed back to the trigger by the card must not count as the user focusing it
let lastPointer = 'mouse'
const focusEl = () => wrap.value?.querySelector(FOCUSABLE) || null
const focusVisible = (el) => { try { return el.matches(':focus-visible') } catch { return true } }
/** Keyboard focus on the trigger or in the card holds it open. Focus left behind by a mouse click does not. */
function holdsFocus() {
  const a = document.activeElement
  return !!a && a !== document.body && (wrap.value?.contains(a) || !!card.value?.contains(a)) && focusVisible(a)
}
function aria() {
  const el = focusEl()
  if (!el || !el.matches('a, button, [role]')) return // aria-expanded means nothing on a plain element
  el.setAttribute('aria-expanded', String(shown.value))
  if (shown.value) el.setAttribute('aria-controls', id); else el.removeAttribute('aria-controls')
}
function toTrigger() {
  const el = focusEl()
  if (!el) return
  quiet = true; el.focus({ preventScroll: true }); quiet = false
}
function onOther(e) { if (e.detail !== id) hide() }
function onDocKey(e) {
  if (e.key !== 'Escape' || !shown.value) return
  const a = document.activeElement
  if (card.value?.contains(a) || wrap.value?.contains(a)) e.stopPropagation() // this Esc was for the card, not for a dialog it sits in
  close()
}
function onDocDown(e) { if (!wrap.value?.contains(e.target) && !card.value?.contains(e.target)) hide() }
function onScroll(e) { if (!(e.target instanceof Node && card.value?.contains(e.target))) close() } // scrolling inside the card is fine
function listen(on) {
  const f = on ? 'addEventListener' : 'removeEventListener'
  document[f]('keydown', onDocKey, true)
  document[f]('pointerdown', onDocDown, true)
  document[f](EVT, onOther)
  window[f]('scroll', onScroll, true)
  window[f]('resize', place)
}
async function reveal() {
  clearTimeout(openTimer); clearTimeout(closeTimer)
  if (shown.value || props.disabled || !hasContent()) return
  document.dispatchEvent(new CustomEvent(EVT, { detail: id })) // any other open hover card closes
  shown.value = true
  aria()
  if (props.load && state.value === 'idle') run()
  await nextTick()
  if (!shown.value) return
  place()
  listen(true)
  if (typeof ResizeObserver !== 'undefined' && card.value) { ro = new ResizeObserver(place); ro.observe(card.value) } // loaded content changes its size
}
function hide() {
  clearTimeout(openTimer); clearTimeout(closeTimer)
  if (!shown.value) return
  shown.value = false
  overCard = false; sticky = false
  aria()
  listen(false)
  ro?.disconnect(); ro = null
}
/** Close, and hand focus back to the trigger when it was inside the card. */
function close() {
  const inside = !!card.value?.contains(document.activeElement)
  hide()
  if (inside) toTrigger()
}
function scheduleOpen() {
  clearTimeout(closeTimer)
  if (props.disabled || shown.value) return
  clearTimeout(openTimer)
  openTimer = setTimeout(reveal, props.openDelay)
}
const held = () => overTrigger || overCard || sticky || holdsFocus()
/** Something left: close after the delay unless the pointer or keyboard focus is still on the trigger or the card by then. */
function settle() {
  if (held()) return
  clearTimeout(openTimer); clearTimeout(closeTimer)
  if (shown.value) closeTimer = setTimeout(() => { if (!held()) hide() }, props.closeDelay)
}

function onEnter(e) { if (e.pointerType !== 'touch') { overTrigger = true; scheduleOpen() } }
function onLeave(e) { if (e.pointerType !== 'touch') { overTrigger = false; settle() } }
function onFocusIn(e) { if (!quiet && focusVisible(e.target)) scheduleOpen() }
function onFocusOut(e) { if (!wrap.value?.contains(e.relatedTarget) && !card.value?.contains(e.relatedTarget)) settle() }
function onDown(e) { lastPointer = e.pointerType || 'mouse' }
function onClick(e) {
  if (props.disabled || !hasContent()) return
  if ((e.pointerType || lastPointer) === 'touch' && !shown.value) { // first tap: show the card instead of following the link
    e.preventDefault(); e.stopPropagation()
    sticky = true
    reveal()
    return
  }
  // Any other click goes through to the link or button, and the card gets out of the way. It stays away until the pointer leaves
  // and comes back, because nothing reopens it: the focus a mouse click leaves behind is not keyboard focus.
  hide()
}
function tabbables() { return card.value ? [...card.value.querySelectorAll(FOCUSABLE)] : [] }
function onTriggerKey(e) {
  lastPointer = 'key'
  if (e.key !== 'Tab' || e.shiftKey || !shown.value) return
  const first = tabbables()[0]
  if (first) { e.preventDefault(); first.focus({ preventScroll: true }) }
}
function onCardEnter(e) { if (e.pointerType !== 'touch') { overCard = true; clearTimeout(closeTimer) } }
function onCardLeave(e) { if (e.pointerType !== 'touch') { overCard = false; settle() } }
function onCardClick(e) {
  if (props.closeOnClick && e.target.closest('a[href], button, [role="button"], [role="menuitem"]') && !e.target.closest('[data-hc-keep]')) close()
}
function onCardKey(e) {
  if (e.key !== 'Tab') return
  const els = tabbables(), a = document.activeElement
  if (e.shiftKey) {
    if (!els.length || a === els[0] || a === panel.value) { e.preventDefault(); toTrigger() }
  } else if (!els.length || a === els[els.length - 1]) {
    // Leaving the card: put focus on the trigger and let the browser's own Tab carry on from there.
    toTrigger()
    hide()
  }
}

watch(shown, (v) => { model.value = v })
watch(model, (v) => { if (!!v !== shown.value) v ? reveal() : hide() })
watch(() => props.disabled, (v) => { if (v) hide() })
onMounted(() => { aria(); if (model.value) reveal() })
onBeforeUnmount(hide)
defineExpose({ show: reveal, hide, reload: run })
</script>
<template>
  <span ref="wrap" class="inline-flex min-w-0 max-w-full" @pointerenter="onEnter" @pointerleave="onLeave" @focusin="onFocusIn" @focusout="onFocusOut"
    @pointerdown="onDown" @click.capture="onClick" @keydown="onTriggerKey">
    <slot />
    <Teleport to="body">
      <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-100 motion-reduce:transition-none">
        <!-- The ::before reaches 8px past the card on every side, so the pointer can cross the gap from the trigger without leaving. -->
        <div v-if="shown" :id="id" ref="card" role="dialog" :aria-label="label || view.title || 'Details'" :data-side="side" :style="[pos, { width }]"
          class="fixed z-[88] max-w-[calc(100vw/var(--z)-16px)] before:absolute before:-inset-2 before:content-['']"
          @pointerenter="onCardEnter" @pointerleave="onCardLeave" @click="onCardClick" @keydown="onCardKey" @focusout="onFocusOut">
          <div ref="panel" tabindex="-1" class="relative flex max-h-[min(440px,calc(var(--vh)-16px))] flex-col overflow-hidden rounded-xl border border-line bg-surface text-[13px] leading-[19px] text-ink-2 shadow-lg outline-none">
            <div v-if="state === 'loading'" class="p-4" data-hc-loading>
              <div class="flex items-center gap-3" aria-hidden="true">
                <Skeleton variant="circle" size="44px" />
                <Skeleton :lines="2" width="150px" />
              </div>
              <Skeleton :lines="3" class="mt-4" label="Loading details" />
            </div>
            <div v-else-if="state === 'error'" role="alert" class="flex items-center gap-2.5 p-4">
              <Icon name="alert-circle" class="!size-4 text-red-600 dark:text-red-400" />
              <span class="min-w-0 flex-1 text-ink-2 [overflow-wrap:anywhere]">{{ err }}</span>
              <Btn size="sm" icon="refresh" data-hc-keep @click="retry">Retry</Btn>
            </div>
            <template v-else>
              <div :class="['min-h-0 flex-1 overflow-y-auto', $slots.content && !flush && 'p-4']">
                <slot name="content" :data="data" :close="close">
                  <div class="flex items-start gap-3 p-4">
                    <Avatar v-if="avatarName" :name="avatarName" size="lg" :square="square" />
                    <div v-else-if="view.icon" class="grid size-11 shrink-0 place-items-center rounded-[10px] bg-surface-3 text-ink-2 [&_svg]:size-5"><Icon :name="view.icon" /></div>
                    <div class="min-w-0 flex-1 self-center">
                      <div class="text-[14.5px] font-semibold leading-5 text-ink [overflow-wrap:anywhere]">{{ view.title }}</div>
                      <div v-if="view.sub" class="mt-0.5 text-[12.5px] leading-[18px] text-ink-3 [overflow-wrap:anywhere]">{{ view.sub }}</div>
                    </div>
                  </div>
                  <dl v-if="view.rows.length" class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 border-t border-line px-4 py-3 text-[12.5px] leading-[18px]">
                    <template v-for="(r, k) in view.rows" :key="k">
                      <dt class="text-ink-3">{{ r[0] }}</dt>
                      <dd class="min-w-0 font-medium text-ink [overflow-wrap:anywhere]">{{ r[1] }}</dd>
                    </template>
                  </dl>
                </slot>
              </div>
              <div v-if="$slots.actions" class="flex shrink-0 flex-wrap items-center gap-2 border-t border-line bg-surface-2 px-4 py-2.5"><slot name="actions" :data="data" :close="close" /></div>
            </template>
          </div>
        </div>
      </Transition>
    </Teleport>
  </span>
</template>
