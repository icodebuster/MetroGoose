<script setup>
/**
 * Choose or drop an image, then frame it inside a window of a fixed shape: logos, avatars, banner pictures.
 * <ImageCropper v-model="avatar" round :output-width="256" :max-size="5" @crop="({ blob }) => upload(blob)" />
 * v-model: the framed image as a data URL, `output-width` px wide and output-width / aspect high, or '' when there is none.
 * aspect: width / height of the window (1 square, 16 / 9, 3). round: a circle mask for avatars; the image itself stays a rectangle.
 * Drag to move; zoom with the slider, the wheel or a pinch. The image always covers the window. The wheel zooms once the image
 *   has been clicked or focused, so scrolling down a long form never zooms it by accident; a pinch works at any time.
 * Keys, with the image focused: arrows nudge (Shift for bigger steps), + and - zoom, 0 puts it back to the middle.
 * accept (default image/*) and max-size (MB) are checked before a file is read, and anything that is not an image is refused.
 *   The reason shows under the control and `reject` fires with [{ name, reason }].
 * src: an image to start from, a URL or a data URL. Without it, a value already in v-model is loaded so it can be framed again.
 * output-type: image/png (default, keeps transparency), image/jpeg or image/webp. quality: 0 to 1 for the last two. max-zoom: default 4.
 * width: the window's width on screen in px (default 280); it shrinks to fit a narrow container. label: accessible name.
 * readonly shows the result only. disabled locks it. error: red border. title / hint: the wording of the empty zone.
 * Emits `crop` { blob, dataUrl, width, height, type, name } after each change, `reject`, and `remove`.
 * Exposes load(fileOrUrl), browse(), remove() and reset().
 */
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, shallowRef, useId, watch } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import Slider from './Slider.vue'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  aspect: { type: Number, default: 1 },
  round: Boolean,
  outputWidth: { type: Number, default: 512 },
  outputType: { type: String, default: 'image/png' },
  quality: { type: Number, default: 0.92 },
  accept: { type: String, default: 'image/*' },
  maxSize: Number,
  maxZoom: { type: Number, default: 4 },
  src: String,
  width: { type: Number, default: 280 },
  label: { type: String, default: 'Image' },
  title: String,
  hint: String,
  readonly: Boolean,
  disabled: Boolean,
  error: Boolean,
})
const model = defineModel({ type: String, default: '' })
const emit = defineEmits(['crop', 'reject', 'remove'])
const uid = useId()

const PAD = 20 // the shaded margin round the window, where the rest of the image stays in sight
const root = ref(null), stage = ref(null), zone = ref(null), input = ref(null)
const img = shallowRef(null) // { el, w, h, name, url, revoke, vector }
const view = reactive({ cx: 0, cy: 0, zoom: 1 }) // the image point at the centre of the window (in image px), and the zoom
const room = ref(props.width + PAD * 2) // the width there is for the stage, in CSS px
const dragging = ref(false), focused = ref(false), over = ref(false)
const rejected = ref(null)
const locked = computed(() => props.disabled || props.readonly)
const ratio = computed(() => (props.aspect > 0 ? props.aspect : 1))
const win = computed(() => { const w = Math.max(64, Math.min(props.width, room.value - PAD * 2)); return { w, h: w / ratio.value } })
/** The part of the image inside the window, in the image's own px. At zoom 1 the image only just covers the window. */
function seen(zoom = view.zoom) { const i = img.value, w = Math.min(i.w, i.h * ratio.value) / zoom; return { w, h: w / ratio.value } }
const scale = computed(() => (img.value ? win.value.w / seen().w : 1)) // CSS px per image px
const imgStyle = computed(() => {
  const i = img.value, s = scale.value
  return { width: i.w * s + 'px', height: i.h * s + 'px', transform: `translate(${PAD + win.value.w / 2 - view.cx * s}px, ${PAD + win.value.h / 2 - view.cy * s}px)` }
})
const soft = computed(() => !!img.value && !img.value.vector && seen().w < props.outputWidth - 0.5)
const percent = (z) => Math.round(z * 100) + '%'

/* ---- framing: everything is kept in image px, so the result does not depend on how big the control is drawn ---- */
/** Keep the zoom in range and the window inside the image. */
function settle() {
  const i = img.value
  if (!i) return
  view.zoom = Math.min(props.maxZoom, Math.max(1, view.zoom))
  const s = seen()
  view.cx = Math.min(i.w - s.w / 2, Math.max(s.w / 2, view.cx))
  view.cy = Math.min(i.h - s.h / 2, Math.max(s.h / 2, view.cy))
}
/** Move the image by dx, dy CSS px. */
function pan(dx, dy) {
  if (!img.value) return
  view.cx -= dx / scale.value
  view.cy -= dy / scale.value
  settle()
  queue()
}
/** Zoom to z, keeping the image point under (ax, ay) where it is. The anchor is in CSS px from the window's corner: its middle by default. */
function zoomTo(z, ax = win.value.w / 2, ay = win.value.h / 2) {
  if (!img.value) return
  const ox = ax - win.value.w / 2, oy = ay - win.value.h / 2, before = scale.value
  const px = view.cx + ox / before, py = view.cy + oy / before
  view.zoom = Math.min(props.maxZoom, Math.max(1, z))
  const after = win.value.w / seen().w
  view.cx = px - ox / after
  view.cy = py - oy / after
  settle()
  queue()
}
function recentre() { const i = img.value; if (i) { view.zoom = 1; view.cx = i.w / 2; view.cy = i.h / 2 } }
function reset() { if (img.value && !locked.value) { recentre(); queue() } }

/* ---- the result ---- */
let timer = 0, lastOut = model.value || ''
function queue() { clearTimeout(timer); timer = setTimeout(emitOut, 140) } // while dragging or sliding, wait for a pause
function flush() { if (timer) { clearTimeout(timer); emitOut() } }
function emitOut() {
  timer = 0
  const i = img.value
  if (!i) return
  const ow = Math.max(1, Math.round(props.outputWidth)), oh = Math.max(1, Math.round(ow / ratio.value))
  const c = document.createElement('canvas')
  c.width = ow; c.height = oh
  const ctx = c.getContext('2d')
  ctx.imageSmoothingQuality = 'high'
  if (props.outputType === 'image/jpeg') { ctx.fillStyle = 'white'; ctx.fillRect(0, 0, ow, oh) } // JPEG has no transparency
  const s = seen()
  ctx.drawImage(i.el, view.cx - s.w / 2, view.cy - s.h / 2, s.w, s.h, 0, 0, ow, oh)
  let url = ''
  try { url = c.toDataURL(props.outputType, props.quality) } catch { refuse(i.name, 'This image is locked by the site it came from. Download it, then choose the file.'); return }
  lastOut = url
  model.value = url
  c.toBlob((blob) => emit('crop', { blob, dataUrl: url, width: ow, height: oh, type: props.outputType, name: i.name }), props.outputType, props.quality)
}

/* ---- choosing an image ---- */
const acceptList = computed(() => props.accept.split(',').map((s) => s.trim().toLowerCase()).filter(Boolean))
const KIND = { 'image/jpeg': 'JPG', 'image/jpg': 'JPG', 'image/png': 'PNG', 'image/webp': 'WebP', 'image/gif': 'GIF', 'image/svg+xml': 'SVG', 'image/avif': 'AVIF' }
const kindOf = (a) => (a.startsWith('.') ? a.slice(1).toUpperCase() : KIND[a] || (a.split('/')[1] || a).toUpperCase())
const acceptLabel = computed(() => { const n = [...new Set(acceptList.value.filter((a) => a !== 'image/*').map(kindOf))]; return n.length > 1 ? `${n.slice(0, -1).join(', ')} or ${n[n.length - 1]}` : n[0] || '' })
const hintText = computed(() => props.hint ?? [acceptLabel.value || 'Any image', props.maxSize && `up to ${props.maxSize} MB`].filter(Boolean).join(', '))
function accepts(f) {
  const name = (f.name || '').toLowerCase(), type = (f.type || '').toLowerCase().replace('image/jpg', 'image/jpeg')
  return !acceptList.value.length || acceptList.value.some((a) => (a.startsWith('.') ? name.endsWith(a) : a.endsWith('/*') ? type.startsWith(a.slice(0, -1)) : type === a.replace('image/jpg', 'image/jpeg')))
}
function sizeText(b) { return b < 1024 * 1024 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1024 / 1024).toFixed(b < 10 * 1024 * 1024 ? 1 : 0)} MB` }
/** Why a file cannot be used, or '' when it can. */
function check(f) {
  const type = (f.type || '').toLowerCase()
  if (!type.startsWith('image/')) return `Not an image. ${acceptLabel.value ? `Use ${acceptLabel.value}.` : 'Choose a picture file.'}`
  if (!accepts(f)) return `${kindOf(type)} is not accepted here.${acceptLabel.value ? ` Use ${acceptLabel.value}.` : ''}`
  if (props.maxSize && f.size > props.maxSize * 1024 * 1024) return `${sizeText(f.size)} is over the ${props.maxSize} MB limit`
  return ''
}
function refuse(name, reason) { rejected.value = { name, reason }; emit('reject', [{ name, reason }]) }
function release() { const i = img.value; if (i?.revoke) URL.revokeObjectURL(i.url) }
let loads = 0
/** Read an image from a URL and put it on the stage. quiet: do not send a result (it is the value we were given). */
function show(url, name, { revoke = false, quiet = false, type = '' } = {}) {
  const el = new Image(), mine = ++loads
  const drop = () => { if (revoke) URL.revokeObjectURL(url) }
  if (/^https?:/i.test(url)) el.crossOrigin = 'anonymous'
  el.onload = () => {
    if (mine !== loads) { drop(); return } // a newer choice overtook this one
    if (!el.naturalWidth || !el.naturalHeight) { drop(); refuse(name, 'This file could not be read as an image'); return }
    release()
    img.value = { el, w: el.naturalWidth, h: el.naturalHeight, name, url, revoke, vector: type === 'image/svg+xml' || /^data:image\/svg|\.svg([?#]|$)/i.test(url) }
    rejected.value = null
    recentre()
    if (!quiet) emitOut()
  }
  el.onerror = () => { drop(); if (mine === loads) refuse(name, 'This file could not be read as an image') }
  el.src = url
}
const nameOf = (url) => (/^(data|blob):/i.test(url) ? 'image' : decodeURIComponent(url.split(/[?#]/)[0].split('/').pop() || 'image'))
/** Use a File (checked against accept and max-size first) or a URL. */
function load(source, name) {
  if (locked.value || !source) return
  if (typeof source === 'string') { show(source, name || nameOf(source)); return }
  const why = check(source)
  if (why) { refuse(source.name || 'file', why); return }
  show(URL.createObjectURL(source), source.name || 'image', { revoke: true, type: source.type })
}
function browse() { if (!locked.value) input.value?.click() }
function onPick(e) { load(e.target.files?.[0]); e.target.value = '' } // reset, so choosing the same file again still fires change
function remove() {
  if (locked.value) return
  release()
  loads++
  clearTimeout(timer); timer = 0
  img.value = null; rejected.value = null
  lastOut = ''
  model.value = ''
  emit('remove')
  nextTick(() => zone.value?.focus())
}
// dragenter and dragleave fire for every child, so count them to know when the pointer has really left.
let depth = 0
function onEnter() { if (!locked.value) { depth++; over.value = true } }
function onLeave() { depth = Math.max(0, depth - 1); if (!depth) over.value = false }
function onOver(e) { if (e.dataTransfer) e.dataTransfer.dropEffect = locked.value ? 'none' : 'copy' }
function onDrop(e) { depth = 0; over.value = false; load(e.dataTransfer?.files?.[0]) }

/* ---- pointer, wheel and keys. Screen px divided by the UI zoom are the control's own CSS px. ---- */
const touches = new Map()
let pinch = null
const point = (e) => { const z = currentZoom(); return { x: e.clientX / z, y: e.clientY / z } }
const corner = () => { const r = stage.value.getBoundingClientRect(), z = currentZoom(); return { x: r.left / z + PAD, y: r.top / z + PAD } } // of the window
function grip() { const [a, b] = [...touches.values()]; return { far: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } }
function onDown(e) {
  if (locked.value || !img.value || (e.pointerType === 'mouse' && e.button !== 0)) return
  e.preventDefault()
  try { stage.value.setPointerCapture(e.pointerId) } catch { /* nothing to capture */ }
  stage.value.focus({ preventScroll: true })
  touches.set(e.pointerId, point(e))
  pinch = touches.size === 2 ? { ...grip(), zoom: view.zoom } : null
  dragging.value = true
}
function onMove(e) {
  const was = touches.get(e.pointerId)
  if (!was) return
  const now = point(e)
  touches.set(e.pointerId, now)
  if (touches.size === 1) pan(now.x - was.x, now.y - was.y)
  else if (pinch) { // two fingers: their midpoint moves the image, the distance between them zooms it
    const g = grip(), c = corner()
    pan(g.x - pinch.x, g.y - pinch.y)
    zoomTo(pinch.zoom * (g.far / pinch.far), g.x - c.x, g.y - c.y)
    pinch.x = g.x; pinch.y = g.y
  }
}
function onUp(e) {
  if (!touches.delete(e.pointerId)) return
  pinch = touches.size === 2 ? { ...grip(), zoom: view.zoom } : null
  if (!touches.size) { dragging.value = false; flush() }
}
function onWheel(e) {
  if (locked.value || !img.value) return
  // A trackpad pinch arrives as a wheel with ctrlKey. A plain wheel only zooms once the image has focus; until then the page scrolls.
  if (!e.ctrlKey && document.activeElement !== stage.value) return
  e.preventDefault()
  const c = corner(), p = point(e)
  zoomTo(view.zoom * Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0015)), p.x - c.x, p.y - c.y)
}
function onKey(e) {
  if (locked.value || !img.value || e.metaKey || e.ctrlKey || e.altKey) return
  const step = e.shiftKey ? 40 : 8
  const move = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key]
  if (move) pan(move[0], move[1])
  else if (e.key === '+' || e.key === '=') zoomTo(view.zoom * 1.1)
  else if (e.key === '-' || e.key === '_') zoomTo(view.zoom / 1.1)
  else if (e.key === '0') reset()
  else return
  e.preventDefault()
}

/* ---- values from outside ---- */
watch(model, (v) => {
  v = v || ''
  if (v === lastOut) return
  lastOut = v
  if (v) show(v, 'image', { quiet: true })
  else { release(); loads++; img.value = null }
})
watch(() => props.src, (s) => { if (s) show(s, nameOf(s)) })
watch(() => [ratio.value, props.outputWidth, props.outputType, props.quality, props.maxZoom], () => { if (img.value) { settle(); queue() } })
let ro = null
function measure() { const r = root.value?.getBoundingClientRect(); if (r?.width) room.value = r.width / currentZoom() }
onMounted(() => {
  measure()
  if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(measure); ro.observe(root.value) }
  if (props.src) show(props.src, nameOf(props.src), { quiet: !!model.value })
  else if (model.value) show(model.value, 'image', { quiet: true })
})
onBeforeUnmount(() => { ro?.disconnect(); clearTimeout(timer); loads++; release() })
watch(() => currentZoom(), () => nextTick(measure))
defineExpose({ load, browse, remove, reset })

// A chequered backdrop shows where a logo is transparent. It is drawn from the surface tokens, so it follows the theme.
const CHEQUER = { backgroundImage: 'repeating-conic-gradient(var(--color-surface-3) 0 25%, var(--color-surface) 0 50%)', backgroundSize: '16px 16px' }
const LINE = 'absolute bg-white/50'
</script>
<template>
  <div ref="root" role="group" :aria-label="label" :class="['w-full min-w-0', disabled && 'opacity-60']" :style="{ maxWidth: width + PAD * 2 + 'px' }">
    <input ref="input" type="file" class="hidden" :accept="accept" :disabled="locked" tabindex="-1" aria-hidden="true" @change="onPick" />

    <div v-if="readonly" :class="['grid max-w-full place-items-center overflow-hidden border border-line bg-surface-3 text-ink-4', round ? 'rounded-full' : 'rounded-lg']" :style="{ width: width + 'px', aspectRatio: String(ratio) }">
      <img v-if="model" :src="model" :alt="label" class="size-full object-cover" />
      <Icon v-else :name="round ? 'user' : 'image'" class="!size-7" />
    </div>

    <template v-else>
      <div v-if="img" ref="stage" role="application" :tabindex="disabled ? -1 : 0" :aria-label="`${label}. Arrow keys move the image, plus and minus zoom, zero puts it back.`" :aria-describedby="`${uid}-hint`"
        :style="[{ height: win.h + PAD * 2 + 'px' }, CHEQUER]"
        :class="['relative w-full touch-none select-none overflow-hidden rounded-xl border outline-none focus-visible:focus-ring',
          error ? 'border-red-300 dark:border-red-500/60' : focused ? 'border-brand-500' : 'border-line-strong', disabled ? 'cursor-not-allowed' : dragging ? 'cursor-grabbing' : 'cursor-grab']"
        @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp" @pointercancel="onUp" @wheel="onWheel" @keydown="onKey" @focus="focused = true" @blur="focused = false"
        @dragenter.prevent="onEnter" @dragover.prevent="onOver" @dragleave="onLeave" @drop.prevent="onDrop">
        <img :src="img.url" alt="" draggable="false" class="pointer-events-none absolute left-0 top-0 max-w-none select-none" :style="imgStyle" />
        <!-- The window: its huge shadow shades everything outside it. A light ring marks the edge on any image. -->
        <div data-window :class="['pointer-events-none absolute overflow-hidden shadow-[0_0_0_999px_rgba(16,24,40,.55)] ring-2 ring-white/90 dark:shadow-[0_0_0_999px_rgba(0,0,0,.62)]', round ? 'rounded-full' : 'rounded-md']"
          :style="{ left: PAD + 'px', top: PAD + 'px', width: win.w + 'px', height: win.h + 'px' }">
          <template v-if="dragging">
            <i :class="[LINE, 'inset-y-0 left-1/3 w-px']" /><i :class="[LINE, 'inset-y-0 left-2/3 w-px']" /><i :class="[LINE, 'inset-x-0 top-1/3 h-px']" /><i :class="[LINE, 'inset-x-0 top-2/3 h-px']" />
          </template>
        </div>
        <div v-if="over" class="pointer-events-none absolute inset-0 grid place-items-center bg-brand-50/90 text-[13.5px] font-semibold text-brand-700">Drop to replace</div>
      </div>

      <div v-else ref="zone" role="button" :tabindex="disabled ? -1 : 0" :aria-disabled="disabled || undefined" :aria-describedby="hintText ? `${uid}-zone` : undefined"
        :style="{ minHeight: win.h + PAD * 2 + 'px' }"
        :class="['flex w-full flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-4 text-center outline-none transition-colors focus-visible:focus-ring motion-reduce:transition-none',
          over ? 'border-brand-500 bg-brand-50' : error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong',
          disabled ? 'cursor-not-allowed bg-surface-2' : !over && 'hover:border-ink-4 hover:bg-surface-2']"
        @click="browse" @keydown.enter.prevent="browse" @keydown.space.prevent="browse"
        @dragenter.prevent="onEnter" @dragover.prevent="onOver" @dragleave="onLeave" @drop.prevent="onDrop">
        <span :class="['mb-2.5 grid size-10 place-items-center [&_svg]:size-5', round ? 'rounded-full' : 'rounded-lg', over ? 'bg-brand-100 text-brand-700' : 'bg-surface-3 text-ink-3']"><Icon :name="round ? 'user' : 'image'" /></span>
        <p class="text-[13.5px] text-ink-2">{{ over ? 'Drop to use it' : title || 'Drag an image here' }}<template v-if="!over && !disabled"> or <span class="font-semibold text-brand-700">browse</span></template></p>
        <p v-if="hintText" :id="`${uid}-zone`" class="mt-1 text-[12.5px] text-ink-3">{{ hintText }}</p>
      </div>

      <template v-if="img">
        <p :id="`${uid}-hint`" class="mt-1.5 text-[12px] leading-4 text-ink-3">Drag to move. Scroll or pinch to zoom.</p>
        <div class="mt-1.5 flex items-center gap-1">
          <Btn variant="ghost" size="sm" icon="zoom-out" title="Zoom out" :disabled="disabled || view.zoom <= 1" @click="zoomTo(view.zoom / 1.25)" />
          <Slider class="flex-1" :min="1" :max="maxZoom" :step="0.05" :model-value="view.zoom" :format="percent" tooltip="never" label="Zoom" :disabled="disabled" @update:model-value="(z) => zoomTo(z)" />
          <Btn variant="ghost" size="sm" icon="zoom-in" title="Zoom in" :disabled="disabled || view.zoom >= maxZoom" @click="zoomTo(view.zoom * 1.25)" />
          <span class="num w-10 shrink-0 text-right text-[12.5px] text-ink-3" aria-hidden="true">{{ percent(view.zoom) }}</span>
        </div>
        <div class="mt-1.5 flex flex-wrap items-center gap-1">
          <Btn variant="ghost" size="sm" icon="upload" :disabled="disabled" @click="browse">Replace</Btn>
          <Btn variant="ghost" size="sm" icon="trash" :disabled="disabled" @click="remove">Remove</Btn>
          <span class="flex-1" />
          <span class="num text-[12px] text-ink-4" :title="img.name">{{ img.w }} × {{ img.h }} px</span>
        </div>
        <p v-if="soft" class="mt-1.5 flex items-start gap-1.5 text-[12.5px] leading-[18px] text-amber-700 dark:text-amber-300 [&_svg]:size-3.5">
          <Icon name="alert-triangle" class="mt-0.5 shrink-0" />This part of the image is smaller than the {{ outputWidth }} px result, so it may look soft.
        </p>
      </template>

      <div v-if="rejected" role="alert" class="mt-2 flex items-center gap-2.5 rounded-lg border border-red-200 bg-red-50 py-1.5 pl-3 pr-1.5 dark:border-red-500/30 dark:bg-red-500/10">
        <Icon name="alert-circle" class="!size-4 shrink-0 text-red-700 dark:text-red-300" />
        <div class="min-w-0 flex-1 text-[12.5px] leading-[18px]">
          <div class="truncate font-medium text-ink" :title="rejected.name">{{ rejected.name }}</div>
          <div class="text-red-700 dark:text-red-300">{{ rejected.reason }}</div>
        </div>
        <Btn variant="ghost" size="sm" icon="x" title="Dismiss" @click="rejected = null" />
      </div>
    </template>
  </div>
</template>
