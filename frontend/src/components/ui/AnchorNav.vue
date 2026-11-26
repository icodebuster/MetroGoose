<script setup>
/**
 * "On this page": a list of the sections of a long page that follows the scroll and jumps to a section.
 * <AnchorNav v-model="section" :items="[{ id: 'client', label: 'Client' }, { id: 'stand', label: 'Stand', level: 2 }]" :offset="64" />
 * <AnchorNav target="#quote-form" headings="h2, h3" :root="scrollBox" variant="bar" />
 * items: [{ id, label, level? }]. id is the id of the section (or its heading) on the page; level 2 and 3 are indented.
 * target: instead of items, a container (a CSS selector or an element) whose headings become the list. headings: which elements
 *   to collect (default "h2, h3"); the label is the heading's text, the level its rank, and a heading without an id is given one.
 * root: the element that scrolls (a CSS selector or an element). Leave it off when the page itself scrolls.
 * offset: pixels kept clear above a section, the height of a sticky header. It is used both when jumping and when working out
 *   which section is in view.
 * v-model: id of the section in view. It changes as the reader scrolls; set it to jump to a section.
 * variant: list (default, a column with a marker line beside the current item) | bar (one row for the top of a long form,
 *   with the marker under the current item; it scrolls sideways when the sections do not fit).
 * title: a small heading above the list ("On this page"). label: the accessible name of the navigation.
 * Pressing an item scrolls to its section (at once when reduced motion is on) and moves focus to it, so Tab carries on from there.
 * Nothing is written to the URL, so it is safe with the hash router. Emits navigate(id) when an item is pressed.
 * With no sections it renders nothing.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  items: { type: Array, default: () => [] },
  target: { type: [String, Object], default: null },
  headings: { type: String, default: 'h2, h3' },
  root: { type: [String, Object], default: null },
  offset: { type: Number, default: 0 },
  variant: { type: String, default: 'list' },
  title: String,
  label: { type: String, default: 'On this page' },
})
const active = defineModel({ type: String, default: null })
const emit = defineEmits(['navigate'])
const list = ref(null)

const resolve = (v) => (typeof v === 'string' ? document.querySelector(v) : v?.$el || v || null)
const rootEl = () => resolve(props.root)

/* ---- the sections: given, or collected from the target's headings ---- */
const found = ref([])
const slug = (s) => String(s).toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'section'
function collect() {
  const box = resolve(props.target)
  if (!box) { found.value = []; return }
  const els = [...box.querySelectorAll(props.headings)]
  const rank = (el) => Number(/^H([1-6])$/.exec(el.tagName)?.[1]) || 0
  const top = Math.min(...els.map(rank).filter(Boolean), 6)
  const next = els.map((el) => {
    if (!el.id) { let id = slug(el.textContent), n = 2; const base = id; while (document.getElementById(id)) id = `${base}-${n++}`; el.id = id }
    return { id: el.id, label: el.textContent.trim(), level: rank(el) ? rank(el) - top + 1 : 1 }
  })
  if (JSON.stringify(next) !== JSON.stringify(found.value)) found.value = next
}
const sections = computed(() => (props.target ? found.value : props.items).filter((it) => it && it.id))
const sectionEl = (id) => { const r = rootEl(); return (r && r.querySelector('#' + CSS.escape(id))) || document.getElementById(id) }

/* ---- which section is in view ---- */
// A press on an item names the section outright: on a short last section the scroll cannot bring it to the top, so the
// scroll position alone would light the wrong one. The press holds until the reader scrolls again.
let hold = null // { id, settled }
let idle = 0, raf = 0
function measure() {
  const its = sections.value
  if (!its.length) return null
  const r = rootEl(), z = currentZoom()
  const base = r ? r.getBoundingClientRect().top : 0
  const sc = r || document.scrollingElement || document.documentElement
  // At the very end the last section is the one in view, however short it is.
  if (sc.scrollHeight - sc.clientHeight > 4 && sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 2) {
    for (let i = its.length - 1; i >= 0; i--) if (sectionEl(its[i].id)) return its[i].id
  }
  let cur = null
  for (const it of its) {
    const el = sectionEl(it.id)
    if (!el) continue
    if (cur == null) cur = it.id
    if ((el.getBoundingClientRect().top - base) / z <= props.offset + 12) cur = it.id
    else break
  }
  return cur
}
function update() {
  const id = measure()
  if (id != null && id !== active.value) { internal = id; active.value = id }
}
function settle() { if (hold) hold.settled = true }
function onScroll() {
  if (hold && !hold.settled) { clearTimeout(idle); idle = setTimeout(settle, 140); return }
  hold = null
  cancelAnimationFrame(raf)
  raf = requestAnimationFrame(update)
}

/* ---- jumping ---- */
const reduced = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
function scrollToId(id, { focus = false, smooth = true } = {}) {
  const el = sectionEl(id)
  if (!el) return false
  const r = rootEl(), z = currentZoom()
  const behavior = smooth && !reduced() ? 'smooth' : 'auto'
  hold = { id, settled: false }
  clearTimeout(idle); idle = setTimeout(settle, 400)
  if (r) r.scrollTo({ top: r.scrollTop + (el.getBoundingClientRect().top - r.getBoundingClientRect().top) / z - props.offset, behavior })
  else window.scrollTo({ top: window.scrollY + el.getBoundingClientRect().top / z - props.offset, behavior })
  if (focus) {
    // Focus goes to the section so the next Tab lands inside it. preventScroll: the smooth scroll above is already on its way.
    if (!el.hasAttribute('tabindex') && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) el.setAttribute('tabindex', '-1')
    el.focus({ preventScroll: true })
  }
  return true
}
let internal = null // the id this component last wrote to v-model, so its own updates do not scroll
function go(it) {
  internal = it.id
  active.value = it.id
  scrollToId(it.id, { focus: true })
  emit('navigate', it.id)
}
watch(active, (id) => { if (id != null && id !== internal) scrollToId(id); internal = null })

/* ---- the marker ---- */
const mark = ref(null) // { pos, size }
function placeMarker() {
  const el = list.value?.querySelector('[aria-current]')
  if (!el) { mark.value = null; return }
  const bar = props.variant === 'bar'
  mark.value = bar ? { pos: el.offsetLeft, size: el.offsetWidth } : { pos: el.offsetTop, size: el.offsetHeight }
  // Keep the current item in view inside the bar without scrolling the page.
  if (bar) {
    const box = list.value, l = el.offsetLeft - 16, r = el.offsetLeft + el.offsetWidth + 16
    if (l < box.scrollLeft) box.scrollTo({ left: Math.max(0, l), behavior: reduced() ? 'auto' : 'smooth' })
    else if (r > box.scrollLeft + box.clientWidth) box.scrollTo({ left: r - box.clientWidth, behavior: reduced() ? 'auto' : 'smooth' })
  }
}
const markStyle = computed(() => {
  if (!mark.value) return { opacity: 0 }
  return props.variant === 'bar' ? { transform: `translateX(${mark.value.pos}px)`, width: mark.value.size + 'px' } : { transform: `translateY(${mark.value.pos}px)`, height: mark.value.size + 'px' }
})
watch([active, sections, () => props.variant], () => nextTick(placeMarker), { flush: 'post' })

/* ---- wiring ---- */
let bound = null, mo = null, ro = null
function bind() {
  unbind()
  bound = rootEl() || window
  bound.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', onScroll, { passive: true })
  const box = props.target && resolve(props.target)
  if (box && typeof MutationObserver !== 'undefined') { mo = new MutationObserver(() => { collect(); onScroll() }); mo.observe(box, { childList: true, subtree: true, characterData: true }) }
  collect()
  nextTick(() => { update(); placeMarker() })
}
function unbind() {
  bound?.removeEventListener('scroll', onScroll)
  window.removeEventListener('resize', onScroll)
  mo?.disconnect(); mo = null; bound = null
}
onMounted(() => {
  bind()
  if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(placeMarker); watch(list, (el, old) => { old && ro.unobserve(old); el && ro.observe(el) }, { immediate: true }) }
})
watch(() => [props.root, props.target, props.headings], () => nextTick(bind))
watch(sections, () => nextTick(update))
onBeforeUnmount(() => { unbind(); ro?.disconnect(); clearTimeout(idle); cancelAnimationFrame(raf) })
defineExpose({ scrollTo: (id) => scrollToId(id, { focus: false }), refresh: () => { collect(); update() } })

const PAD = { 1: 'pl-3.5', 2: 'pl-7', 3: 'pl-10' }
</script>
<template>
  <nav v-if="sections.length" :aria-label="label" :data-anchor-nav="variant" class="min-w-0 text-[13px]">
    <div v-if="title" :class="['text-[10.5px] font-bold uppercase leading-4 tracking-[0.08em] text-ink-3', variant === 'bar' ? 'sr-only' : 'mb-2']">{{ title }}</div>
    <!-- bar: one row with the marker under the current item -->
    <ul v-if="variant === 'bar'" ref="list" role="list" class="relative flex min-w-0 gap-1 overflow-x-auto border-b border-line [scrollbar-width:none]">
      <li v-for="it in sections" :key="it.id" class="shrink-0">
        <button type="button" :data-anchor="it.id" :aria-current="it.id === active ? 'location' : undefined" @click="go(it)"
          :class="['inline-flex h-10 items-center whitespace-nowrap rounded-t-md px-3 outline-none transition-colors duration-150 focus-visible:shadow-[inset_0_0_0_2px_var(--color-brand-500)] motion-reduce:transition-none',
            it.id === active ? 'font-semibold text-brand-700' : 'font-medium text-ink-3 hover:text-ink']">{{ it.label }}</button>
      </li>
      <li aria-hidden="true" data-anchor-marker class="pointer-events-none absolute bottom-0 left-0 h-0.5 rounded-full bg-brand-500 transition-[transform,width,opacity] duration-200 ease-out motion-reduce:transition-none" :style="markStyle" />
    </ul>
    <!-- list: a rule down the side, and a marker that slides along it to the current item -->
    <ul v-else ref="list" role="list" class="relative flex min-w-0 flex-col border-l border-line">
      <li v-for="it in sections" :key="it.id" class="min-w-0">
        <button type="button" :data-anchor="it.id" :aria-current="it.id === active ? 'location' : undefined" @click="go(it)"
          :class="['block w-full min-w-0 rounded-r-md py-1.5 pr-2 text-left leading-[18px] outline-none transition-colors duration-150 focus-visible:shadow-[inset_0_0_0_2px_var(--color-brand-500)] motion-reduce:transition-none',
            PAD[it.level] || PAD[1], (it.level || 1) > 1 && 'text-[12.5px]',
            it.id === active ? 'font-semibold text-brand-700' : 'text-ink-3 hover:text-ink']">{{ it.label }}</button>
      </li>
      <li aria-hidden="true" data-anchor-marker class="pointer-events-none absolute -left-px top-0 w-0.5 rounded-full bg-brand-500 transition-[transform,height,opacity] duration-200 ease-out motion-reduce:transition-none" :style="markStyle" />
    </ul>
  </nav>
</template>
