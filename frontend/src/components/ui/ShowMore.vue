<script setup>
/**
 * Clamps long text to a few lines, or a list to a few items, with a toggle that only appears when something is hidden.
 * <ShowMore :lines="3">{{ lead.requirements }}</ShowMore>
 * <ShowMore :lines="4"><RichTextView :html="quote.terms" /></ShowMore>
 * <ShowMore :items="4" class="flex flex-wrap items-center gap-1.5"><Badge v-for="c in crew" :key="c">{{ c }}</Badge></ShowMore>
 * Text: `lines` (default 3) is counted in lines of the first text in the slot. The content is measured, and measured again whenever
 *   it or its container changes size, so the toggle comes and goes as the text starts or stops fitting. The last line fades out.
 *   The slot takes any content: paragraphs, links, a RichTextView. Tabbing to a link in the hidden part opens it.
 * List: `items` shows that many children of the slot and hides the rest; the toggle reads "+4 more". Put the items straight in the
 *   slot (not inside a wrapper), and put layout classes on ShowMore itself: it is the list. tag: its element (default div; ul or ol
 *   for li items, and the toggle is then wrapped in an li).
 * v-model:expanded. more-label and less-label ("Show more" / "Show less"); in more-label, {n} is the number of hidden items.
 * inline (text only): the toggle sits at the end of the last line and the text fades out before it. Use it for plain text;
 *   content with mixed line heights (headings, lists) is cut cleaner by the default.
 * The toggle is a button with aria-expanded and aria-controls. Emits toggle(expanded).
 */
import { computed, nextTick, onBeforeUnmount, onMounted, onUpdated, ref, useId, watch } from 'vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  lines: { type: Number, default: 3 },
  items: Number,
  moreLabel: String,
  lessLabel: { type: String, default: 'Show less' },
  inline: Boolean,
  tag: { type: String, default: 'div' },
})
const model = defineModel('expanded', { type: Boolean, default: false })
const emit = defineEmits(['toggle'])
const id = 'more-' + useId()
const open = ref(!!model.value)
watch(model, (v) => { open.value = !!v })
function toggle(next = !open.value) {
  if (next === open.value) return
  open.value = next // the parent owns the v-model, so the component works from its own copy
  model.value = next
  emit('toggle', next)
}
const isList = computed(() => props.items != null)

/* ---- text: how tall `lines` lines are, and whether the content is taller ---- */
const box = ref(null), inner = ref(null), btn = ref(null)
const lineH = ref(20) // px
const fontPx = ref(13)
const limit = ref(0) // px from the top of the box to the bottom of line `lines`
const clipped = ref(false)
const btnW = ref(0)
/** The block whose text starts the first line: its line height is the unit, and its top is where counting starts. */
function firstBlock(el) {
  for (let n = el; ;) {
    const kid = [...n.childNodes].find((c) => c.nodeType === 1 || (c.nodeType === 3 && c.textContent.trim()))
    if (!kid || kid.nodeType === 3 || /^(inline|contents|none)/.test(getComputedStyle(kid).display)) return n
    n = kid
  }
}
function measure() {
  const el = inner.value
  if (!el || isList.value) return
  const z = currentZoom() // rects are in zoomed px, computed styles in CSS px
  const first = firstBlock(el), cs = getComputedStyle(first)
  const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2 || 20
  const all = el.getBoundingClientRect()
  const top = (first.getBoundingClientRect().top - all.top) / z + (first === el ? 0 : (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.borderTopWidth) || 0))
  lineH.value = lh
  fontPx.value = parseFloat(cs.fontSize) || 13
  limit.value = Math.round((top + Math.max(1, props.lines) * lh) * 100) / 100
  clipped.value = all.height / z > limit.value + 1
  if (btn.value) btnW.value = Math.ceil(btn.value.getBoundingClientRect().width / z)
}
const clamped = computed(() => !isList.value && clipped.value && !open.value)
const inlineNow = computed(() => props.inline && clamped.value)
const boxStyle = computed(() => {
  if (!clamped.value) return null
  const lh = lineH.value
  // The fade is a mask, so it works on any background. Default: the last line fades downwards. inline: it fades out sideways before the toggle.
  const mask = inlineNow.value
    ? { maskImage: `linear-gradient(black, black), linear-gradient(to right, black calc(100% - ${btnW.value + 56}px), transparent calc(100% - ${btnW.value + 10}px))`, maskSize: `100% calc(100% - ${lh}px + 0.5px), 100% ${lh}px`, maskPosition: 'left top, left bottom', maskRepeat: 'no-repeat' }
    : { maskImage: `linear-gradient(to bottom, black calc(100% - ${lh}px), rgb(0 0 0 / 0.2))` }
  return { maxHeight: limit.value + 'px', ...mask, WebkitMaskImage: mask.maskImage, WebkitMaskSize: mask.maskSize, WebkitMaskPosition: mask.maskPosition, WebkitMaskRepeat: mask.maskRepeat }
})
// inline: the toggle is laid over the end of the last line, in that line's own size.
const btnStyle = computed(() => (inlineNow.value ? { top: limit.value - lineH.value + 'px', height: lineH.value + 'px', lineHeight: lineH.value + 'px', fontSize: fontPx.value + 'px' } : null))
// A link in the hidden part can still take focus (Tab, find in page), and the browser then scrolls the clipped box to it: open instead.
function reveal() {
  if (box.value?.scrollTop) box.value.scrollTop = 0
  if (clamped.value) toggle(true)
}
function onFocusIn(e) {
  if (!clamped.value) return
  if (box.value.scrollTop || e.target.getBoundingClientRect().bottom > box.value.getBoundingClientRect().bottom + 1) reveal()
}

/* ---- list: children past `items` are hidden with the hidden attribute, so they are out of the tab order and the accessibility tree ---- */
const list = ref(null)
const total = ref(0)
const hiddenCount = computed(() => Math.max(0, total.value - Math.max(0, props.items ?? 0)))
function applyList() {
  const el = list.value
  if (!el || !isList.value) return
  const kids = [...el.children].filter((k) => !k.hasAttribute('data-show-more-toggle'))
  total.value = kids.length
  kids.forEach((k, i) => { k.hidden = !open.value && i >= props.items })
}

const label = computed(() => {
  if (open.value) return props.lessLabel
  if (isList.value) return (props.moreLabel || '+{n} more').replace('{n}', hiddenCount.value)
  return props.moreLabel || 'Show more'
})
const showToggle = computed(() => (isList.value ? hiddenCount.value > 0 : clipped.value))
const sync = () => (isList.value ? applyList() : measure())
let ro = null, mo = null
function observe() {
  ro?.disconnect(); mo?.disconnect()
  if (isList.value) {
    if (list.value && typeof MutationObserver !== 'undefined') { mo = new MutationObserver(applyList); mo.observe(list.value, { childList: true }) }
  } else if (inner.value && typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(measure); ro.observe(inner.value)
  }
}
onMounted(() => { sync(); observe() })
onUpdated(sync)
watch(isList, () => nextTick(() => { sync(); observe() }))
watch(() => [props.lines, props.items, props.inline, open.value], () => nextTick(sync))
onBeforeUnmount(() => { ro?.disconnect(); mo?.disconnect() })
const TOGGLE = 'rounded font-semibold text-brand-600 hover:underline focus-visible:focus-ring'
</script>
<template>
  <component :is="tag" v-if="isList" :id="id" ref="list" :data-expanded="open">
    <slot />
    <component :is="tag === 'ul' || tag === 'ol' ? 'li' : 'span'" v-if="showToggle" data-show-more-toggle class="inline-flex list-none">
      <button type="button" :aria-expanded="open" :aria-controls="id" :class="[TOGGLE, 'whitespace-nowrap px-1 text-[12.5px] leading-[22px]']" @click="toggle()">{{ label }}</button>
    </component>
  </component>
  <div v-else :data-expanded="open" :data-clipped="clipped">
    <div class="relative">
      <div :id="id" ref="box" :class="clamped && 'overflow-hidden'" :style="boxStyle" @focusin="onFocusIn" @scroll="reveal">
        <div ref="inner" class="flow-root"><slot /></div>
      </div>
      <button v-if="showToggle" ref="btn" type="button" :aria-expanded="open" :aria-controls="id" :style="btnStyle" @click="toggle()"
        :class="[TOGGLE, 'whitespace-nowrap text-[13px]', inlineNow ? 'absolute right-0' : 'mt-1 block leading-5']">{{ label }}</button>
    </div>
  </div>
</template>
