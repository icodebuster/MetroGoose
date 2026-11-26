<script setup>
/**
 * Full-screen viewer for photos, renders and documents.
 * <Lightbox v-model:open="open" v-model:index="index" :items="files" @download="(f) => log(f)" />
 * items: [{ src, name, type?, meta?, thumb? }]. type: image | pdf | other. Without one it is guessed from the extension in `name`,
 *   and when the name has none, from `src`. meta: a line under the name ("2.4 MB · Mei Lin"). thumb: a smaller image for the strip.
 * Images are fitted to the screen (never enlarged past their own size). Zoom with the buttons, the wheel, a pinch or a double-click;
 *   drag to pan while zoomed; rotate in quarter turns. PDFs show in a frame, with a button to open them in a new tab.
 *   Anything else, and an image that fails to load, shows its FileIcon, its name and a Download button.
 * Moving: the previous and next buttons, a swipe, the thumbnail strip, or Left and Right, Home and End. loop goes round at the ends.
 * Keys: Esc closes. + and - zoom, 0 fits, R rotates. While an image is zoomed in, the arrow keys pan it instead of changing file.
 * thumbnails (default on): the strip, shown when there is more than one file. download (default on): the Download button, a real
 *   download of `src` under `name`; it also emits download(item). max-zoom: default 8 (times the fitted size). label: the dialog's name.
 * Slots: #toolbar="{ item, index, close }" for extra buttons before Download (kit buttons work: the bars follow the theme, only the stage is always dark).
 * It is a modal dialog teleported to body: focus is kept inside and goes back to what opened it, and the page behind does not scroll.
 * Emits change(index) when the file changes. Once a PDF frame has been clicked the browser sends keys to the PDF, so Esc needs the Close button.
 */
defineOptions({ inheritAttrs: false })
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import Btn from './Btn.vue'
import FileIcon from './FileIcon.vue'
import Icon from './Icon.vue'
import Spinner from './Spinner.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  items: { type: Array, default: () => [] },
  thumbnails: { type: Boolean, default: true },
  download: { type: Boolean, default: true },
  loop: Boolean,
  maxZoom: { type: Number, default: 8 },
  label: { type: String, default: 'File viewer' },
})
const open = defineModel('open', { type: Boolean, default: false })
const index = defineModel('index', { type: Number, default: 0 })
const emit = defineEmits(['change', 'download'])
const root = ref(null), stage = ref(null), strip = ref(null)

/* ---- which file, and what kind it is ---- */
const IMAGE = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'avif', 'bmp']
const extOf = (s) => /\.([a-z0-9]+)(?:[?#].*)?$/i.exec(String(s || ''))?.[1].toLowerCase() || ''
function kindOf(it) {
  if (!it) return 'other'
  if (['image', 'pdf', 'other'].includes(it.type)) return it.type
  const src = String(it.src || ''), mime = /^data:([^;,]+)/i.exec(src)?.[1].toLowerCase() || ''
  const ext = extOf(it.name) || (mime || src.startsWith('blob:') ? '' : extOf(src))
  if (ext) return IMAGE.includes(ext) ? 'image' : ext === 'pdf' ? 'pdf' : 'other'
  return mime.startsWith('image/') ? 'image' : mime === 'application/pdf' ? 'pdf' : 'other'
}
/** The tile for a file whose name has no extension to read. */
const tileType = (it) => (extOf(it?.name) ? undefined : { image: 'img', pdf: 'pdf' }[kindOf(it)])
const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi))
const i = ref(0) // the parent owns v-model:index, so the viewer works from its own copy
const cur = computed(() => props.items[i.value] || null)
const kind = computed(() => kindOf(cur.value))
const failed = ref(false)
const isImage = computed(() => kind.value === 'image' && !failed.value)
const count = computed(() => props.items.length)
const canPrev = computed(() => count.value > 1 && (props.loop || i.value > 0))
const canNext = computed(() => count.value > 1 && (props.loop || i.value < count.value - 1))
function go(n) {
  const len = count.value
  if (!len) return
  const to = props.loop ? ((n % len) + len) % len : clamp(n, 0, len - 1)
  if (to === i.value) return
  i.value = to
  index.value = to
  emit('change', to)
  nextTick(() => centreThumb())
}
const step = (d) => go(i.value + d)
watch(index, (v) => {
  const to = clamp(Number(v) || 0, 0, Math.max(0, count.value - 1))
  if (to !== i.value) { i.value = to; nextTick(() => centreThumb()) }
})
watch(count, (len) => { if (i.value > len - 1) go(Math.max(0, len - 1)) })
// A different file on the stage (another index, or the list changed under this one) starts fitted and upright, in a fresh layer.
const shown = computed(() => (cur.value ? `${i.value}\n${cur.value.name}\n${cur.value.src}` : ''))
const layer = ref(0)
watch(shown, () => {
  // A control inside the old layer (the Download button of a file with no preview) is about to go: keep focus in the viewer.
  if (stage.value?.querySelector('[data-lb-layer]')?.contains(document.activeElement)) root.value?.focus({ preventScroll: true })
  layer.value++
  resetView()
}, { flush: 'sync' })

/* ---- the image: fitted size, then zoom, pan and rotation on top. All lengths are CSS px of the zoomed page. ---- */
const nat = ref(null) // { w, h } once the image has loaded
const box = ref({ w: 0, h: 0 }) // the stage
const scale = ref(1), tx = ref(0), ty = ref(0), rot = ref(0)
const animate = ref(false) // buttons, keys and double-click glide; drags, pinches and the wheel follow the hand
const dragging = ref(false)
const swipe = ref(0)
const PAD = 24
function resetView() { nat.value = null; failed.value = false; scale.value = 1; tx.value = 0; ty.value = 0; rot.value = 0; swipe.value = 0; animate.value = false; lastTap = null }
const fitted = computed(() => {
  const n = nat.value, b = box.value
  if (!n || !b.w || !b.h) return null
  const turned = Math.abs(rot.value / 90) % 2 === 1
  const fw = turned ? n.h : n.w, fh = turned ? n.w : n.h // footprint after rotation
  const k = Math.min((b.w - PAD * 2) / fw, (b.h - PAD * 2) / fh, 1)
  return { w: n.w * k, h: n.h * k, fw: fw * k, fh: fh * k }
})
/** Keep the picture from being dragged out of sight: it can move only as far as it overhangs the stage. */
function bound(x, y, s = scale.value) {
  const f = fitted.value, b = box.value
  if (!f || s <= 1) return [0, 0]
  const mx = Math.max(0, (f.fw * s - b.w) / 2 + PAD), my = Math.max(0, (f.fh * s - b.h) / 2 + PAD)
  return [clamp(x, -mx, mx), clamp(y, -my, my)]
}
/** Zoom to `next`, keeping the point c (measured from the middle of the stage) where it is. */
function zoomTo(next, c = { x: 0, y: 0 }, smooth = true) {
  if (!isImage.value || !fitted.value) return
  const n = clamp(next, 1, props.maxZoom), k = n / scale.value
  animate.value = smooth
  const [x, y] = bound(c.x - (c.x - tx.value) * k, c.y - (c.y - ty.value) * k, n)
  scale.value = n; tx.value = x; ty.value = y
}
const zoomIn = () => zoomTo(scale.value * 1.5)
const zoomOut = () => zoomTo(scale.value / 1.5)
const fit = () => zoomTo(1)
function rotate() { if (!isImage.value) return; animate.value = true; rot.value += 90; tx.value = 0; ty.value = 0 }
function pan(dx, dy) { animate.value = true; [tx.value, ty.value] = bound(tx.value + dx, ty.value + dy) }
const imgStyle = computed(() => {
  const f = fitted.value
  if (!f) return { opacity: 0 }
  return { width: f.w + 'px', height: f.h + 'px', transform: `translate(calc(-50% + ${tx.value}px), calc(-50% + ${ty.value}px)) rotate(${rot.value}deg) scale(${scale.value})` }
})
function onLoad(e) { nat.value = { w: e.target.naturalWidth || 800, h: e.target.naturalHeight || 600 } }

/* ---- pointer: drag to pan, pinch to zoom, double-click or double-tap to zoom, swipe to change file ---- */
const pts = new Map()
let drag = null, pinch = null, lastTap = null
function pt(e) {
  const r = stage.value.getBoundingClientRect(), z = currentZoom()
  return { x: (e.clientX - r.left - r.width / 2) / z, y: (e.clientY - r.top - r.height / 2) / z }
}
const two = () => { const [a, b] = [...pts.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } }
function onDown(e) {
  if (e.button > 0 || e.target.closest('button, a, iframe, [data-lb-ui]')) return
  stage.value.setPointerCapture?.(e.pointerId)
  const p = pt(e)
  pts.set(e.pointerId, p)
  animate.value = false
  if (pts.size === 2 && isImage.value) {
    pinch = { ...two(), s: scale.value, tx: tx.value, ty: ty.value }
    drag = null; swipe.value = 0
  } else if (pts.size === 1) {
    drag = { x: p.x, y: p.y, tx: tx.value, ty: ty.value, t: performance.now(), moved: false }
    dragging.value = true
  }
}
function onMove(e) {
  if (!pts.has(e.pointerId)) return
  const p = pt(e)
  pts.set(e.pointerId, p)
  if (pinch && pts.size >= 2) {
    const now = two(), n = clamp((pinch.s * now.d) / pinch.d, 1, props.maxZoom), k = n / pinch.s
    const [x, y] = bound(now.x - (pinch.x - pinch.tx) * k, now.y - (pinch.y - pinch.ty) * k, n) // what was between the fingers stays between them
    scale.value = n; tx.value = x; ty.value = y
  } else if (drag) {
    const dx = p.x - drag.x, dy = p.y - drag.y
    if (Math.hypot(dx, dy) > 4) drag.moved = true
    if (isImage.value && scale.value > 1) [tx.value, ty.value] = bound(drag.tx + dx, drag.ty + dy)
    else if (count.value > 1 && drag.moved && Math.abs(dx) > Math.abs(dy)) swipe.value = dx
  }
}
function onUp(e, cancelled = false) {
  if (!pts.has(e.pointerId)) return
  const p = pts.get(e.pointerId)
  pts.delete(e.pointerId)
  if (pinch) { // a finger lifted: the one still down carries on as a pan
    if (pts.size < 2) { pinch = null; const rest = [...pts.values()][0]; drag = rest ? { x: rest.x, y: rest.y, tx: tx.value, ty: ty.value, t: 0, moved: true } : null }
    if (!pts.size) dragging.value = false
    return
  }
  const d = drag
  drag = null; dragging.value = false
  if (!d) return
  const dx = swipe.value
  animate.value = true
  swipe.value = 0
  if (cancelled) return
  if (Math.abs(dx) > 56) { step(dx < 0 ? 1 : -1); return }
  // Two quick taps in the same place zoom in on that spot, or back out to fit.
  const now = performance.now()
  if (d.moved || !isImage.value || now - d.t > 350) return
  if (lastTap && now - lastTap.t < 400 && Math.hypot(p.x - lastTap.x, p.y - lastTap.y) < 30) { lastTap = null; zoomTo(scale.value > 1 ? 1 : 2.5, p) }
  else lastTap = { t: now, x: p.x, y: p.y }
}
function onWheel(e) {
  if (!isImage.value) return
  e.preventDefault()
  const lines = e.deltaMode === 1 ? 16 : 1
  zoomTo(scale.value * Math.exp(-e.deltaY * lines * (e.ctrlKey ? 0.01 : 0.0018)), pt(e), false) // ctrl + wheel is a trackpad pinch: smaller steps
}

/* ---- keys ---- */
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), iframe, [tabindex]:not([tabindex="-1"])'
function onKey(e) {
  e.stopPropagation() // modal: shortcuts of the page behind must not fire
  if (e.key === 'Escape') { e.preventDefault(); close(); return }
  if (e.key === 'Tab') { // focus stays inside the viewer
    const els = [...root.value.querySelectorAll(FOCUSABLE)]
    const a = document.activeElement, first = els[0], last = els[els.length - 1]
    if (!els.length) e.preventDefault()
    else if (e.shiftKey && (a === first || a === root.value)) { e.preventDefault(); last.focus() }
    else if (!e.shiftKey && a === last) { e.preventDefault(); first.focus() }
    return
  }
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest?.('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) return
  const zoomed = isImage.value && scale.value > 1
  const k = e.key
  if (k === 'ArrowLeft') zoomed ? pan(80, 0) : step(-1)
  else if (k === 'ArrowRight') zoomed ? pan(-80, 0) : step(1)
  else if (k === 'ArrowUp' && zoomed) pan(0, 80)
  else if (k === 'ArrowDown' && zoomed) pan(0, -80)
  else if (k === 'Home') go(0)
  else if (k === 'End') go(count.value - 1)
  else if ((k === '+' || k === '=') && isImage.value) zoomIn()
  else if ((k === '-' || k === '_') && isImage.value) zoomOut()
  else if (k === '0' && isImage.value) fit()
  else if ((k === 'r' || k === 'R') && isImage.value) rotate()
  else return
  e.preventDefault()
}
// If focus has dropped out to the page (a focused control was removed, a dialog opened from the toolbar has closed),
// keys would go nowhere and Esc would not close: take focus back and handle the key here.
function onStrayKey(e) {
  const r = root.value
  if (!r || r.contains(e.target) || (e.target !== document.body && e.target !== document.documentElement)) return
  r.focus({ preventScroll: true })
  onKey(e)
}

/* ---- thumbnails ---- */
const badThumbs = reactive(new Set())
const thumbOf = (it, k) => (badThumbs.has(k) ? '' : it.thumb || (kindOf(it) === 'image' ? it.src : ''))
function centreThumb(smooth = true) {
  const el = strip.value, t = el?.querySelector(`[data-thumb="${i.value}"]`)
  if (!el || !t) return
  const calm = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
  el.scrollTo({ left: t.offsetLeft - (el.clientWidth - t.offsetWidth) / 2, behavior: smooth && !calm ? 'smooth' : 'auto' })
}

/* ---- open and close: remember what had focus, lock the page scroll (keeping the width the scrollbar took), watch the stage size ---- */
let opener = null, shell = null, restore = null, ro = null
function lock() {
  const el = document.documentElement, was = { overflow: el.style.overflow, paddingRight: el.style.paddingRight }
  const before = el.clientWidth
  el.style.overflow = 'hidden'
  const gap = el.clientWidth - before
  if (gap > 0) el.style.paddingRight = `${gap}px`
  restore = () => { el.style.overflow = was.overflow; el.style.paddingRight = was.paddingRight; restore = null }
}
function sizeStage() {
  if (!stage.value) return
  const r = stage.value.getBoundingClientRect(), z = currentZoom()
  box.value = { w: r.width / z, h: r.height / z }
  ;[tx.value, ty.value] = bound(tx.value, ty.value)
}
function close() { open.value = false }
watch(open, (v) => {
  if (v) {
    opener = document.activeElement
    shell = root.value // still in the DOM while the close transition runs, unlike the ref
    i.value = clamp(Number(index.value) || 0, 0, Math.max(0, count.value - 1))
    resetView()
    badThumbs.clear()
    lock()
    document.addEventListener('keydown', onStrayKey, true)
    sizeStage()
    if (typeof ResizeObserver !== 'undefined' && stage.value) { ro = new ResizeObserver(sizeStage); ro.observe(stage.value) }
    nextTick(() => { root.value?.focus({ preventScroll: true }); centreThumb(false) })
  } else {
    restore?.()
    document.removeEventListener('keydown', onStrayKey, true)
    ro?.disconnect(); ro = null
    pts.clear(); drag = pinch = null; dragging.value = false
    const back = opener, was = shell
    opener = shell = null
    // Give focus back unless something else has taken it since (a confirm dialog opened from the toolbar, a new page).
    // After the key press that closed it has finished, so an Esc or Enter never lands in the field that gets the focus.
    setTimeout(() => { const a = document.activeElement; if (back?.isConnected && (!a || a === document.body || was?.contains(a))) back.focus?.({ preventScroll: true }) })
  }
}, { immediate: true, flush: 'post' })
onBeforeUnmount(() => { restore?.(); ro?.disconnect(); document.removeEventListener('keydown', onStrayKey, true) })
const NAV = 'absolute top-1/2 z-[2] grid size-10 -translate-y-1/2 place-items-center rounded-full border border-line bg-surface/90 text-ink-2 shadow-md transition-colors hover:bg-surface hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-nav-strong disabled:opacity-40 max-sm:size-9 [&_svg]:size-5'
</script>
<template>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-100 motion-reduce:transition-none">
      <div v-if="open" ref="root" v-bind="$attrs" role="dialog" aria-modal="true" :aria-label="label" tabindex="-1" class="fixed inset-0 z-[75] flex flex-col bg-nav outline-none" @keydown="onKey">
        <header class="flex shrink-0 items-center gap-2 border-b border-line bg-surface py-2 pl-4 pr-2 max-sm:pl-3">
          <FileIcon v-if="cur" :name="cur.name" :type="tileType(cur)" size="sm" class="max-sm:hidden" />
          <div class="min-w-0 flex-1">
            <h2 class="truncate text-[14px] font-semibold leading-5 text-ink" :title="cur?.name">{{ cur ? cur.name || 'Untitled file' : label }}</h2>
            <p v-if="cur" class="truncate text-[12px] leading-4 text-ink-3"><span class="num" data-lb-count>{{ i + 1 }} of {{ count }}</span><template v-if="cur.meta"> · {{ cur.meta }}</template></p>
          </div>
          <span class="sr-only" aria-live="polite">{{ cur ? `${cur.name || 'File'}, ${i + 1} of ${count}` : '' }}</span>
          <div v-if="$slots.toolbar && cur" class="flex shrink-0 items-center gap-1"><slot name="toolbar" :item="cur" :index="i" :close="close" /></div>
          <Btn v-if="cur && kind === 'pdf' && cur.src" variant="ghost" icon="external" title="Open in a new tab" :href="cur.src" target="_blank" rel="noopener" />
          <Btn v-if="download && cur?.src" variant="ghost" icon="download" title="Download" :href="cur.src" :download="cur.name || 'file'" target="_blank" rel="noopener" data-lb-download @click="emit('download', cur)" />
          <Btn variant="ghost" icon="x" title="Close" data-lb-close @click="close" />
        </header>

        <div ref="stage" :class="['relative min-h-0 flex-1 touch-none select-none overflow-hidden', isImage && scale > 1 && (dragging ? 'cursor-grabbing' : 'cursor-grab')]"
          @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp($event)" @pointercancel="onUp($event, true)" @wheel="onWheel">
          <!-- A string key: v-if siblings get numeric keys from the compiler, and a bare number would collide with them. -->
          <div :key="`file-${layer}`" data-lb-layer :class="['absolute inset-0', animate && 'transition-transform duration-200 ease-out motion-reduce:transition-none']" :style="swipe ? { transform: `translateX(${swipe}px)` } : null">
            <p v-if="!cur" class="grid h-full place-items-center p-6 text-center text-[13.5px] text-nav-text">No files to show</p>
            <template v-else-if="isImage">
              <img :src="cur.src" :alt="cur.name || ''" draggable="false" :style="imgStyle" @load="onLoad" @error="failed = true" @dragstart.prevent
                :class="['absolute left-1/2 top-1/2 max-w-none origin-center will-change-transform', animate && 'transition-transform duration-200 ease-out motion-reduce:transition-none']" />
              <Spinner v-if="!nat" tone="white" class="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2" />
            </template>
            <iframe v-else-if="kind === 'pdf'" :src="cur.src" :title="cur.name || 'PDF document'" class="absolute inset-0 mx-auto size-full max-w-[1100px] border-0 bg-surface sm:inset-y-3 sm:h-[calc(100%-24px)] sm:w-[calc(100%-128px)] sm:rounded-lg" />
            <div v-else class="grid h-full place-items-center overflow-y-auto p-4">
              <div data-lb-ui data-lb-fallback class="flex w-full max-w-[360px] cursor-default select-text flex-col items-center gap-1 rounded-2xl border border-line bg-surface p-6 text-center shadow-lg">
                <FileIcon :name="cur.name" :type="tileType(cur)" size="lg" />
                <div class="mt-2 max-w-full text-[14.5px] font-semibold leading-5 text-ink [overflow-wrap:anywhere]">{{ cur.name || 'Untitled file' }}</div>
                <div v-if="cur.meta" class="text-[12.5px] text-ink-3">{{ cur.meta }}</div>
                <p class="mt-1 flex items-center gap-1.5 text-[13px] text-ink-3 [&_svg]:size-3.5"><Icon v-if="failed" name="alert-circle" class="text-red-600 dark:text-red-400" />{{ failed ? 'This image could not be shown.' : 'There is no preview for this kind of file.' }}</p>
                <Btn v-if="cur.src" variant="primary" icon="download" class="mt-3" :href="cur.src" :download="cur.name || 'file'" target="_blank" rel="noopener" @click="emit('download', cur)">Download</Btn>
              </div>
            </div>
          </div>

          <button v-if="count > 1" type="button" :class="[NAV, 'left-3 max-sm:left-1.5']" aria-label="Previous file" title="Previous" :disabled="!canPrev" data-lb-prev @click="step(-1)"><Icon name="chevron-left" /></button>
          <button v-if="count > 1" type="button" :class="[NAV, 'right-3 max-sm:right-1.5']" aria-label="Next file" title="Next" :disabled="!canNext" data-lb-next @click="step(1)"><Icon name="chevron-right" /></button>

          <div v-if="isImage && nat" data-lb-ui role="group" aria-label="Zoom and rotate" class="absolute bottom-3 left-1/2 z-[2] flex -translate-x-1/2 cursor-default items-center gap-0.5 rounded-full border border-line bg-surface/95 p-1 shadow-lg">
            <Btn size="sm" variant="ghost" icon="zoom-out" title="Zoom out" class="!rounded-full" :disabled="scale <= 1" @click="zoomOut" />
            <button type="button" class="num h-[30px] min-w-[52px] rounded-full px-1.5 text-[12.5px] font-semibold text-ink-2 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring" title="Fit to screen" data-lb-zoom @click="fit">{{ Math.round(scale * 100) }}%</button>
            <Btn size="sm" variant="ghost" icon="zoom-in" title="Zoom in" class="!rounded-full" :disabled="scale >= maxZoom" @click="zoomIn" />
            <i class="mx-0.5 h-4 w-px bg-line" />
            <Btn size="sm" variant="ghost" icon="rotate-cw" title="Rotate" class="!rounded-full" @click="rotate" />
          </div>
        </div>

        <!-- relative: the strip is the offset parent its thumbnails are centred against, and it contains anything visually hidden inside it. -->
        <nav v-if="thumbnails && count > 1" ref="strip" aria-label="Files" class="relative shrink-0 overflow-x-auto border-t border-line bg-surface scrollbar-thin">
          <div class="mx-auto flex w-max gap-2 px-3 py-2">
            <button v-for="(it, k) in items" :key="k" type="button" :data-thumb="k" :aria-label="`${it.name || 'File'}, ${k + 1} of ${count}`" :aria-current="k === i ? 'true' : undefined" :title="it.name" @click="go(k)"
              :class="['grid size-14 shrink-0 place-items-center overflow-hidden rounded-lg border bg-surface-2 transition focus-visible:focus-ring max-sm:size-12',
                k === i ? 'border-brand-500 shadow-[0_0_0_2px_var(--color-brand-500)]' : 'border-line opacity-70 hover:opacity-100']">
              <img v-if="thumbOf(it, k)" :src="thumbOf(it, k)" alt="" draggable="false" class="size-full object-cover" @error="badThumbs.add(k)" />
              <FileIcon v-else :name="it.name" :type="tileType(it)" size="sm" />
            </button>
          </div>
        </nav>
      </div>
    </Transition>
  </Teleport>
</template>
