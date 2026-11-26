<script setup>
/**
 * Slides through content one or several at a time, in place on the page. Swipes on touch and trackpad work natively (CSS scroll snap).
 * <Carousel v-model="index" :per-view="3" :gap="16" counter><Card>...</Card><Card>...</Card><Card>...</Card></Carousel>
 * <Carousel :items="stands" loop :autoplay="5000"><template #slide="{ item, index }">...</template></Carousel>
 * Slots: default, where each child is one slide; or pass items and render each with #slide="{ item, index }".
 * v-model: index of the first slide in view (0 based). Set it to move the carousel.
 * per-view: how many slides show at once (1 by default), or 'auto' to let each slide keep its own width. gap: pixels between slides.
 * peek: pixels of the next slide left showing at the edge, as a hint that there is more.
 * arrows: true (default, Previous and Next over the sides) | 'bottom' (beside the dots, for slides full of text) | false.
 *   They move a whole view at a time and are disabled at the ends unless loop is on. loop: Next on the last view goes back to the first.
 * dots: one dot per view (default on; hidden past 12 views, where the counter takes over). counter: the "2 / 6" read-out.
 * autoplay: milliseconds between moves, 0 for off. It goes round at the end, and waits while the pointer is over the carousel,
 *   while focus is inside it and while the tab is hidden. A Pause / Play button is always shown with it. When reduced motion is on
 *   it starts paused and slides change without animation.
 * label: the accessible name ("Recent stands"). empty-text: shown when there are no slides.
 * Keyboard, with focus anywhere in the carousel: Left and Right move, Home and End jump to the ends.
 * Slides that are out of view are inert, so Tab never lands on something that cannot be seen.
 */
import { Comment, Fragment, Text, computed, nextTick, onBeforeUnmount, onMounted, onUpdated, ref, shallowRef, useId, useSlots, watch } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  items: { type: Array, default: undefined },
  perView: { type: [Number, String], default: 1 },
  gap: { type: Number, default: 16 },
  peek: { type: Number, default: 0 },
  loop: Boolean,
  autoplay: { type: Number, default: 0 },
  arrows: { type: [Boolean, String], default: true },
  dots: { type: Boolean, default: true },
  counter: Boolean,
  label: { type: String, default: 'Carousel' },
  emptyText: { type: String, default: 'Nothing to show yet' },
})
const index = defineModel({ type: Number, default: 0 })
const slots = useSlots()
const uid = 'car-' + useId()
const root = ref(null), track = ref(null)

/* ---- slides from the default slot: every child is one slide (fragments from v-for are opened up) ---- */
function slideNodes() {
  const out = []
  const walk = (nodes) => nodes.forEach((v) => {
    if (v.type === Fragment) walk(Array.isArray(v.children) ? v.children : [])
    else if (v.type !== Comment && !(v.type === Text && !String(v.children).trim())) out.push(v)
  })
  walk(slots.default?.() || [])
  return out
}

/* ---- geometry, read from the track ---- */
const geo = shallowRef({ offs: [], ws: [], view: 0, max: 0 })
const pos = ref(0)
const count = computed(() => geo.value.offs.length)
function measure() {
  const t = track.value
  if (!t) return
  const kids = [...t.children], first = kids[0]?.offsetLeft || 0
  const next = { offs: kids.map((k) => k.offsetLeft - first), ws: kids.map((k) => k.offsetWidth), view: t.clientWidth, max: Math.max(0, t.scrollWidth - t.clientWidth) }
  if (JSON.stringify(next) !== JSON.stringify(geo.value)) geo.value = next
  pos.value = t.scrollLeft
}
const at = (i) => Math.min(geo.value.offs[i] ?? 0, geo.value.max)
// Where the arrows and dots stop: the first slide of each view.
const stops = computed(() => {
  const { offs, ws, view, max } = geo.value, out = []
  let i = 0
  while (i < offs.length) {
    out.push(i)
    if (offs[i] >= max - 1) break
    let j = i + 1
    while (j < offs.length && offs[j] + ws[j] <= offs[i] + view + 1) j++
    i = j
  }
  return out
})
const nearest = (list, x, lastWins) => {
  let best = 0, d = Infinity
  list.forEach((s, p) => { const dd = Math.abs(at(s) - x); if (lastWins ? dd <= d + 0.5 : dd < d - 0.5) { best = p; d = dd } })
  return best
}
// The first index that sits at the same scroll position (near the end several slides share the last position).
const norm = (i) => { const n = count.value; if (!n) return 0; i = Math.max(0, Math.min(i, n - 1)); const x = at(i); let k = i; while (k > 0 && Math.abs(at(k - 1) - x) < 1) k--; return k }

/* ---- where we are ---- */
const moving = ref(null) // the index a programmatic move is heading for
const all = computed(() => geo.value.offs.map((_, i) => i))
const current = computed(() => (moving.value != null ? moving.value : nearest(all.value, pos.value, false)))
const page = computed(() => nearest(stops.value, moving.value != null ? at(moving.value) : pos.value, true))
const pages = computed(() => stops.value.length)
const canPrev = computed(() => pages.value > 1 && (props.loop || page.value > 0))
const canNext = computed(() => pages.value > 1 && (props.loop || page.value < pages.value - 1))
// A slide counts as in view when at least half of it shows. The rest are inert.
const inView = (i) => {
  const { offs, ws, view } = geo.value, x = moving.value != null ? at(moving.value) : pos.value
  const l = Math.max(offs[i], x), r = Math.min(offs[i] + ws[i], x + view)
  return r - l >= ws[i] / 2 - 1
}

/* ---- moving ---- */
const reduced = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
let idle = 0
function settle() {
  clearTimeout(idle)
  moving.value = null
  if (track.value) pos.value = track.value.scrollLeft
  const i = nearest(all.value, pos.value, false)
  if (count.value && i !== index.value) index.value = i
}
function go(i, smooth = true) {
  const t = track.value
  if (!t || !count.value) return
  i = norm(i)
  const left = at(i)
  if (index.value !== i) index.value = i
  if (Math.abs(left - t.scrollLeft) < 1) { settle(); return }
  moving.value = i
  clearTimeout(idle); idle = setTimeout(settle, 700)
  t.scrollTo({ left, behavior: smooth && !reduced() ? 'smooth' : 'auto' })
}
function next(wrap = props.loop) {
  if (page.value < pages.value - 1) go(stops.value[page.value + 1])
  else if (wrap && pages.value > 1) go(0)
}
function prev() {
  if (page.value > 0) go(stops.value[page.value - 1])
  else if (props.loop && pages.value > 1) go(stops.value[pages.value - 1])
}
function onScroll() {
  pos.value = track.value.scrollLeft
  if (moving.value != null) { clearTimeout(idle); idle = setTimeout(settle, 140); return }
  const i = nearest(all.value, pos.value, false)
  if (i !== index.value) index.value = i
}
watch(index, (v) => { if (count.value && norm(v ?? 0) !== current.value) go(v ?? 0) })
function onKey(e) {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input, textarea, select, [contenteditable=""], [contenteditable="true"], [role="slider"]')) return
  const act = { ArrowLeft: prev, ArrowRight: () => next(), Home: () => go(0), End: () => go(count.value - 1) }[e.key]
  if (act) { e.preventDefault(); act() }
}

/* ---- autoplay ---- */
const userPaused = ref(reduced())
const hover = ref(false), focusIn = ref(false), hidden = ref(false)
const playing = computed(() => props.autoplay > 0 && !userPaused.value && pages.value > 1)
const running = computed(() => playing.value && !hover.value && !focusIn.value && !hidden.value)
let timer = 0
function arm() {
  clearTimeout(timer)
  if (running.value) timer = setTimeout(() => { next(true); arm() }, Math.max(800, props.autoplay))
}
watch([running, () => props.autoplay, page], arm)
const onVis = () => { hidden.value = document.hidden }
function onFocusOut(e) { if (!root.value?.contains(e.relatedTarget)) focusIn.value = false }

/* ---- wiring ---- */
let ro = null
onMounted(() => {
  measure()
  if (index.value > 0) nextTick(() => { go(index.value, false); settle() })
  if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => { measure(); if (moving.value == null && track.value && Math.abs(at(norm(index.value)) - track.value.scrollLeft) > 1) go(index.value, false) }); ro.observe(track.value) }
  document.addEventListener('visibilitychange', onVis)
  onVis(); arm()
})
onUpdated(() => { if (track.value && track.value.children.length !== count.value) measure() })
watch(() => [props.perView, props.gap, props.peek], () => nextTick(() => { measure(); go(index.value, false) }))
onBeforeUnmount(() => { ro?.disconnect(); clearTimeout(timer); clearTimeout(idle); document.removeEventListener('visibilitychange', onVis) })
defineExpose({ next, prev, go })

/* ---- looks ---- */
const slideStyle = computed(() => {
  const n = Number(props.perView)
  if (props.perView === 'auto' || !(n > 0)) return { flex: '0 0 auto' }
  const cut = props.peek > 0 ? props.peek + props.gap * n : props.gap * (n - 1)
  return { flex: `0 0 calc((100% - ${cut}px) / ${n})` }
})
const slideAttrs = (i) => ({ role: 'group', 'aria-roledescription': 'slide', 'aria-label': `${i + 1} of ${count.value || i + 1}`, 'data-slide': i, inert: count.value && !inView(i) ? true : undefined, class: 'min-w-0 max-w-full shrink-0 snap-start', style: slideStyle.value })
const showDots = computed(() => props.dots && pages.value > 1 && pages.value <= 12)
const showCounter = computed(() => pages.value > 1 && (props.counter || (props.dots && pages.value > 12)))
const side = computed(() => props.arrows === true && pages.value > 1)
const below = computed(() => props.arrows === 'bottom' && pages.value > 1)
const ARROW = 'grid size-9 shrink-0 place-items-center rounded-full border border-line bg-surface text-ink-2 shadow-sm outline-none transition-[opacity,background-color,color] duration-150 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-surface motion-reduce:transition-none [&_svg]:size-[18px]'
</script>
<template>
  <section ref="root" role="region" aria-roledescription="carousel" :aria-label="label" class="min-w-0" @keydown="onKey"
    @pointerenter="hover = $event.pointerType !== 'touch'" @pointerleave="hover = false" @focusin="focusIn = true" @focusout="onFocusOut">
    <div class="relative min-w-0 rounded-lg has-[[data-carousel-track]:focus-visible]:focus-ring">
      <div :id="uid" ref="track" data-carousel-track :tabindex="count ? 0 : -1" :aria-live="running ? 'off' : 'polite'" :style="{ gap: gap + 'px' }"
        class="relative flex snap-x snap-mandatory overflow-x-auto overscroll-x-contain outline-none [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" @scroll.passive="onScroll" @scrollend="settle">
        <template v-if="items">
          <div v-for="(item, i) in items" :key="i" v-bind="slideAttrs(i)"><slot name="slide" :item="item" :index="i" /></div>
        </template>
        <template v-else>
          <div v-for="(node, i) in slideNodes()" :key="node.key ?? i" v-bind="slideAttrs(i)"><component :is="node" /></div>
        </template>
      </div>
      <template v-if="side">
        <button type="button" data-carousel-prev aria-label="Previous slide" :aria-controls="uid" :disabled="!canPrev" :class="[ARROW, 'absolute left-2 top-1/2 -translate-y-1/2 shadow-md']" @click="prev"><Icon name="chevron-left" /></button>
        <button type="button" data-carousel-next aria-label="Next slide" :aria-controls="uid" :disabled="!canNext" :class="[ARROW, 'absolute right-2 top-1/2 -translate-y-1/2 shadow-md']" @click="next()"><Icon name="chevron-right" /></button>
      </template>
    </div>
    <p v-if="!count" class="py-6 text-center text-[13px] text-ink-3">{{ emptyText }}</p>
    <div v-if="autoplay > 0 && pages > 1 || showDots || showCounter || below" class="mt-3 flex min-h-8 items-center gap-2">
      <button v-if="autoplay > 0 && pages > 1" type="button" data-carousel-play :aria-label="playing ? 'Pause the slides' : 'Play the slides'" :title="playing ? 'Pause' : 'Play'" :class="[ARROW, '!size-8 !shadow-none [&_svg]:!size-3.5']" @click="userPaused = !userPaused">
        <Icon :name="playing ? 'pause' : 'play'" />
      </button>
      <div v-if="showDots" data-carousel-dots class="flex min-w-0 flex-1 flex-wrap items-center justify-center">
        <button v-for="(s, p) in stops" :key="p" type="button" :aria-label="pages === count ? `Go to slide ${p + 1}` : `Go to view ${p + 1} of ${pages}`" :aria-current="p === page ? 'true' : undefined"
          class="group/dot grid h-6 place-items-center rounded-full px-[3px] outline-none focus-visible:focus-ring" @click="go(s)">
          <i :class="['block h-2 rounded-full transition-[width,background-color] duration-200 motion-reduce:transition-none', p === page ? 'w-5 bg-brand-500' : 'w-2 bg-line-strong group-hover/dot:bg-ink-4']" />
        </button>
      </div>
      <span v-else class="flex-1" />
      <span v-if="showCounter" data-carousel-counter class="num shrink-0 text-[12.5px] font-medium text-ink-3" aria-hidden="true">{{ page + 1 }} / {{ pages }}</span>
      <div v-if="below" class="flex shrink-0 items-center gap-1.5">
        <button type="button" data-carousel-prev aria-label="Previous slide" :aria-controls="uid" :disabled="!canPrev" :class="[ARROW, '!size-8 !shadow-none']" @click="prev"><Icon name="chevron-left" /></button>
        <button type="button" data-carousel-next aria-label="Next slide" :aria-controls="uid" :disabled="!canNext" :class="[ARROW, '!size-8 !shadow-none']" @click="next()"><Icon name="chevron-right" /></button>
      </div>
    </div>
  </section>
</template>
