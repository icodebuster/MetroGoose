<script setup>
/**
 * A box to sign in with a mouse, finger or stylus, or by typing a name.
 * <SignaturePad v-model="signature" signer="Morgan Lee" date="2026-10-06" />
 * v-model: a PNG data URL of the ink alone (transparent, twice the pad's size), or '' when the pad is empty.
 * v-model:strokes: the same signature as data, { width, height, lines: [[[x, y, penWidth], ...]], text? }, or null. Give it to
 *   another pad (a larger one, or a readonly one on a document) and it is redrawn sharp at that pad's own size.
 * v-model:mode: 'draw' or 'type'. "Type instead" writes a typed name in a script font, and is how keyboard users sign.
 *   allow-type: false takes the option away.
 * The pad is always light with dark ink, in dark mode too, because the image ends up on a white document.
 *   ink: 'black' (default) or 'blue'. pen-width: the stroke width in px (default 2.4).
 * signer and date print under the baseline (date: ISO or any text). placeholder: the prompt on the line (default "Sign here").
 * height: the pad's height in px (default 180). It fills the width it is given, and resizing never loses the drawing.
 * readonly shows the signature with no controls; disabled dims it. A value that was not drawn here (a stored image) shows as a
 *   picture and must be cleared before signing again. error: red border. label: accessible name (default "Signature").
 * Undo takes back the last stroke; Clear empties the pad. Emits `change` { value, mode, empty } after each stroke or edit, and `clear`.
 * Exposes clear(), undo() and isEmpty().
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, toRaw, watch } from 'vue'
import Btn from './Btn.vue'
import { currentZoom } from '@/lib/display'
import { fmtAny } from '@/lib/dates'
const props = defineProps({
  label: { type: String, default: 'Signature' },
  height: { type: Number, default: 180 },
  signer: String,
  date: String,
  placeholder: { type: String, default: 'Sign here' },
  allowType: { type: Boolean, default: true },
  penWidth: { type: Number, default: 2.4 },
  ink: { type: String, default: 'black' },
  disabled: Boolean,
  readonly: Boolean,
  error: Boolean,
})
const model = defineModel({ type: String, default: '' })
const strokes = defineModel('strokes', { type: Object, default: null })
const mode = defineModel('mode', { type: String, default: 'draw' })
const emit = defineEmits(['change', 'clear'])

const root = ref(null), canvas = ref(null), nameInput = ref(null)
const m = ref(mode.value === 'type' ? 'type' : 'draw') // the mode in use: `mode` only follows once the parent re-renders
const box = ref({ W: 0, H: 0 }) // the pad in CSS px
const count = ref(0) // strokes on the pad
const typed = ref('')
const stored = ref('') // a value from outside that was not drawn here: shown as a picture
const announce = ref('')
let lines = [] // finished strokes, in the space they were drawn in
let base = { w: 0, h: 0 } // that space
let ratio = 1 // canvas pixels per CSS px
let live = null, pen = null // the stroke being drawn and where the pointer last was

const dateText = computed(() => (props.date ? fmtAny(props.date) || props.date : ''))
const caption = computed(() => !!(props.signer || dateText.value))
const lineBottom = computed(() => (caption.value ? 40 : 28)) // the baseline, in px from the bottom of the pad
const showInput = computed(() => m.value === 'type' && !props.readonly && !stored.value)
const canDraw = computed(() => m.value === 'draw' && !props.disabled && !props.readonly && !stored.value)
const empty = computed(() => (stored.value ? false : m.value === 'type' ? !typed.value.trim() : count.value === 0))
const status = computed(() => {
  if (stored.value) return `Signature on file${props.signer ? ` for ${props.signer}` : ''}`
  if (m.value === 'type') return typed.value.trim() ? `Typed signature: ${typed.value.trim()}` : 'No signature'
  if (count.value) return `Signature drawn, ${count.value} ${count.value === 1 ? 'stroke' : 'strokes'}`
  return props.readonly ? 'No signature' : `Empty. Sign with a mouse, finger or stylus${props.allowType ? ', or choose Type instead' : ''}.`
})
const say = (text) => { announce.value = ''; nextTick(() => (announce.value = text)) }

/* ---- drawing ---- */
const INK = { black: 'text-gray-900', blue: 'text-blue-900' } // the canvas reads its ink from this text colour
const SCRIPT = '"Snell Roundhand", "Apple Chancery", "Segoe Script", "Lucida Handwriting", "Brush Script MT", "Bradley Hand", cursive'
const r1 = (n) => Math.round(n * 10) / 10
const r2 = (n) => Math.round(n * 100) / 100
/** Piece i of a stroke: a curve between the midpoints either side of point i - 1, as wide as the pen was there. */
function segment(ctx, pts, i, last) {
  const [x0, y0, w0] = pts[i - 1], [x1, y1, w1] = pts[i]
  const sx = i === 1 ? x0 : (pts[i - 2][0] + x0) / 2, sy = i === 1 ? y0 : (pts[i - 2][1] + y0) / 2
  ctx.beginPath()
  ctx.moveTo(sx, sy)
  ctx.quadraticCurveTo(x0, y0, last ? x1 : (x0 + x1) / 2, last ? y1 : (y0 + y1) / 2)
  ctx.lineWidth = (w0 + w1) / 2
  ctx.stroke()
}
const inkStyle = (ctx, ink) => { ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = ink; ctx.fillStyle = ink }
/** Draw strokes made in a data.width x data.height space into a W x H one: scaled to fit, centred, never stretched. */
function paintLines(ctx, W, H, data, ink) {
  const s = Math.min(W / data.width, H / data.height) || 1
  ctx.save()
  ctx.translate((W - data.width * s) / 2, (H - data.height * s) / 2)
  ctx.scale(s, s)
  inkStyle(ctx, ink)
  for (const pts of data.lines) {
    if (pts.length === 1) { ctx.beginPath(); ctx.arc(pts[0][0], pts[0][1], pts[0][2] * 0.6, 0, Math.PI * 2); ctx.fill(); continue }
    for (let i = 1; i < pts.length; i++) segment(ctx, pts, i, i === pts.length - 1)
  }
  ctx.restore()
}
let meter = null
/** The largest size at which the typed name still fits across the pad. */
function fitText(text, W, H) {
  meter ||= document.createElement('canvas').getContext('2d')
  let px = Math.min(52, Math.max(24, H * 0.3))
  meter.font = `${px}px ${SCRIPT}`
  const wide = meter.measureText(text).width, room = Math.max(60, W - 72)
  if (wide > room) px = Math.max(8, Math.floor((px * room) / wide))
  return px
}
function paintText(ctx, W, H, text, ink, y) {
  const px = fitText(text, W, H)
  ctx.font = `${px}px ${SCRIPT}`
  ctx.fillStyle = ink
  ctx.textAlign = 'center'
  ctx.textBaseline = 'alphabetic'
  ctx.fillText(text, W / 2, y - Math.max(4, px * 0.16))
}
const typeSize = computed(() => fitText(typed.value.trim() || 'Type your name', box.value.W || 320, box.value.H || props.height))
const inkColor = () => (canvas.value ? getComputedStyle(canvas.value).color : 'black')
function context() {
  const ctx = canvas.value.getContext('2d')
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
  return ctx
}
function repaint() {
  const { W, H } = box.value
  if (!canvas.value || !W) return
  const ctx = context()
  ctx.clearRect(0, 0, W, H)
  if (stored.value || showInput.value) return // the picture, or the name field, is on show instead
  if (m.value === 'type') { const text = typed.value.trim(); if (text) paintText(ctx, W, H, text, inkColor(), H - lineBottom.value) }
  else if (lines.length) paintLines(ctx, W, H, { width: base.w, height: base.h, lines }, inkColor())
}
/**
 * Size the canvas to its box. The backing store is devicePixelRatio x the UI zoom, so the ink is sharp on dense screens
 * and when the app is zoomed. The strokes are kept as data and drawn again, so a resize never loses or stretches them.
 */
function fit() {
  const c = canvas.value
  if (!c) return
  const z = currentZoom(), r = c.getBoundingClientRect()
  const W = r2(r.width / z), H = r2(r.height / z)
  if (W < 2 || H < 2) return
  if (live) finish()
  ratio = (window.devicePixelRatio || 1) * z
  const pw = Math.max(1, Math.round(W * ratio)), ph = Math.max(1, Math.round(H * ratio))
  if (c.width !== pw || c.height !== ph) { c.width = pw; c.height = ph }
  box.value = { W, H }
  repaint()
}
/** Before a new stroke, bring the earlier ones into the pad's present size, so everything is in one space again. */
function rebase() {
  const { W, H } = box.value
  if (lines.length && (base.w !== W || base.h !== H)) {
    const s = Math.min(W / base.w, H / base.h) || 1, ox = (W - base.w * s) / 2, oy = (H - base.h * s) / 2
    lines = lines.map((l) => l.map(([x, y, w]) => [r1(x * s + ox), r1(y * s + oy), r2(w * s)]))
  }
  base = { w: W, h: H }
}

/* ---- the pointer: mouse, finger and stylus alike ---- */
// The rect and the pointer are in screen px; dividing by the UI zoom gives the pad's own CSS px.
function at(e) { const r = canvas.value.getBoundingClientRect(), z = currentZoom(); return [(e.clientX - r.left) / z, (e.clientY - r.top) / z] }
/** A stylus sets the width by pressure; a mouse or finger by speed: slow is thicker, fast is thinner. */
function widthFor(e, speed) {
  const p = props.penWidth
  if (e.pointerType === 'pen' && e.pressure > 0 && e.pressure !== 0.5) return p * (0.45 + e.pressure * 1.1)
  return p * Math.min(1.4, Math.max(0.55, 1.55 / (1 + speed * 0.9)))
}
function onDown(e) {
  if (showInput.value) { e.preventDefault(); nameInput.value?.focus(); return }
  if (!canDraw.value || live || (e.pointerType === 'mouse' && e.button !== 0)) return
  e.preventDefault()
  try { canvas.value.setPointerCapture(e.pointerId) } catch { /* nothing to capture */ }
  rebase()
  const [x, y] = at(e), w = widthFor(e, 0.6)
  live = [[r1(x), r1(y), r2(w)]]
  pen = { id: e.pointerId, x, y, t: e.timeStamp, w }
  const ctx = context()
  inkStyle(ctx, inkColor())
  ctx.beginPath(); ctx.arc(x, y, w * 0.6, 0, Math.PI * 2); ctx.fill()
}
function addPoint(e, ctx) {
  const [x, y] = at(e), far = Math.hypot(x - pen.x, y - pen.y)
  if (far < 1.4) return // closer than this is hand tremor, not shape
  const w = pen.w * 0.7 + widthFor(e, far / Math.max(1, e.timeStamp - pen.t)) * 0.3
  live.push([r1(x), r1(y), r2(w)])
  Object.assign(pen, { x, y, t: e.timeStamp, w })
  segment(ctx, live, live.length - 1, false)
}
function onMove(e) {
  if (!live || e.pointerId !== pen.id) return
  const ctx = context()
  inkStyle(ctx, inkColor())
  const all = e.getCoalescedEvents?.() || [] // every sample the browser batched into this event
  for (const ev of all.length ? all : [e]) addPoint(ev, ctx)
}
function finish() {
  if (!live) return
  lines.push(live)
  live = null; pen = null
  count.value = lines.length
  repaint()
  say('Signature captured')
  publish()
}
function onUp(e) { if (live && e.pointerId === pen.id) finish() }

/* ---- the value ---- */
let lastPng = model.value || '', lastData = toRaw(strokes.value) || null
function snapshot() {
  if (m.value === 'type') { const text = typed.value.trim(); return text ? { width: box.value.W, height: box.value.H, lines: [], text } : null }
  return lines.length ? { width: base.w, height: base.h, lines: lines.map((l) => l.map((p) => p.slice())) } : null
}
/** The ink alone on a transparent canvas at twice the pad's size: the same picture on any screen. */
function render(data) {
  if (!data.width || !data.height) return ''
  const c = document.createElement('canvas'), k = 2
  c.width = Math.round(data.width * k); c.height = Math.round(data.height * k)
  const ctx = c.getContext('2d')
  ctx.scale(k, k)
  if (data.text) paintText(ctx, data.width, data.height, data.text, inkColor(), data.height - lineBottom.value)
  else paintLines(ctx, data.width, data.height, data, inkColor())
  return c.toDataURL('image/png')
}
function publish() {
  const data = stored.value ? null : snapshot()
  const png = stored.value || (data ? render(data) : '')
  lastData = data; lastPng = png
  strokes.value = data
  model.value = png
  emit('change', { value: png, mode: m.value, empty: !png })
}
const hasInk = (d) => !!(d && (d.text || d.lines?.length))
/** Take a signature given as data. Returns false when there is nothing in it. */
function adopt(d) {
  if (!hasInk(d)) return false
  stored.value = ''
  if (d.text) { typed.value = String(d.text); lines = []; m.value = 'type' }
  else {
    lines = d.lines.map((l) => l.map((p) => [p[0], p[1], p[2] ?? props.penWidth]))
    base = { w: d.width || box.value.W, h: d.height || box.value.H }
    m.value = 'draw'
  }
  count.value = lines.length
  return true
}
function wipe() { lines = []; live = null; count.value = 0; typed.value = ''; stored.value = '' }
if (!adopt(lastData) && model.value) stored.value = model.value
watch(model, (v) => {
  v = v || ''
  if (v === lastPng) return
  lastPng = v
  if (v && hasInk(strokes.value) && toRaw(strokes.value) !== lastData) return // new strokes came with it: they say what to draw
  wipe()
  stored.value = v
  if (!v && lastData) { lastData = null; strokes.value = null }
  repaint()
})
watch(strokes, (d) => {
  const data = toRaw(d) || null
  if (data === lastData) return
  lastData = data
  if (!adopt(data)) { wipe(); if (model.value && model.value !== lastPng) stored.value = model.value }
  repaint()
})

/* ---- controls ---- */
const focusMode = () => nextTick(() => root.value?.querySelector('[data-mode]')?.focus())
function undo() {
  if (!canDraw.value || !lines.length) return
  lines.pop()
  count.value = lines.length
  repaint()
  say('Last stroke removed')
  publish()
  if (!lines.length) focusMode() // Undo is about to switch off: keep the focus somewhere useful
}
function clear() {
  if (props.disabled || props.readonly) return
  wipe()
  repaint()
  say('Signature cleared')
  publish()
  emit('clear')
  if (m.value === 'type') nextTick(() => nameInput.value?.focus()); else focusMode()
}
function modeChanged(byUser) {
  if (byUser && m.value === 'type' && !typed.value && props.signer) typed.value = props.signer
  nextTick(() => { repaint(); publish() })
  // The button may have been pressed with Enter: wait for that key press to finish before the field takes focus.
  if (byUser && m.value === 'type') setTimeout(() => { nameInput.value?.focus(); nameInput.value?.select() }, 0)
}
function toggleMode() {
  if (props.disabled || stored.value) return
  m.value = m.value === 'type' ? 'draw' : 'type'
  mode.value = m.value
  modeChanged(true)
}
watch(mode, (v) => { const next = v === 'type' ? 'type' : 'draw'; if (next !== m.value) { m.value = next; modeChanged(false) } })
function onType(e) { typed.value = e.target.value; publish() }
defineExpose({ clear, undo, isEmpty: () => empty.value })

let ro = null
onMounted(() => {
  fit()
  // Strokes handed in with no picture beside them: make the picture, so both halves of the value agree.
  if (hasInk(lastData) && !model.value && !props.readonly) publish()
  if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(fit); ro.observe(canvas.value) }
  window.addEventListener('resize', fit) // a browser zoom or a move to another screen changes devicePixelRatio
})
onBeforeUnmount(() => { ro?.disconnect(); window.removeEventListener('resize', fit) })
watch(() => [currentZoom(), props.height, caption.value, props.readonly, props.ink], () => nextTick(fit))
</script>
<template>
  <div ref="root" role="group" :aria-label="label" :class="['min-w-0', disabled && 'opacity-60']">
    <!-- The pad keeps a light face and fixed grey marks in dark mode too: the ink is dark, and the image ends up on a white page. -->
    <div :style="{ height: height + 'px' }" :class="['relative w-full overflow-hidden rounded-xl border bg-white dark:bg-gray-100', INK[ink] || INK.black,
      error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', showInput && 'focus-within:border-brand-500 focus-within:focus-ring']">
      <div aria-hidden="true" class="pointer-events-none absolute inset-x-5 border-b border-gray-300" :style="{ bottom: lineBottom + 'px' }">
        <span class="absolute bottom-1 left-0 text-[15px] leading-none text-gray-400">×</span>
        <span v-if="empty && !readonly && m === 'draw'" class="absolute inset-x-6 bottom-2 truncate text-center text-[13px] leading-none text-gray-400">{{ placeholder }}</span>
      </div>
      <div v-if="caption" class="pointer-events-none absolute inset-x-5 bottom-2.5 flex items-baseline justify-between gap-3 text-[12px] leading-4 text-gray-500">
        <span class="min-w-0 truncate font-medium text-gray-700">{{ signer }}</span>
        <span class="num shrink-0">{{ dateText }}</span>
      </div>
      <img v-if="stored" :src="stored" :alt="status" draggable="false" class="absolute inset-0 size-full select-none object-contain" />
      <canvas ref="canvas" :role="showInput || stored ? undefined : 'img'" :aria-label="showInput || stored ? undefined : status" :aria-hidden="showInput || stored ? 'true' : undefined"
        :class="['absolute inset-0 size-full touch-none select-none', canDraw && 'cursor-crosshair', showInput && !disabled && 'cursor-text']"
        @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp" @pointercancel="onUp" @lostpointercapture="onUp" />
      <input v-if="showInput" ref="nameInput" type="text" :value="typed" maxlength="60" autocomplete="name" spellcheck="false" :disabled="disabled" placeholder="Type your name"
        aria-label="Type your name to sign" :style="{ fontFamily: SCRIPT, fontSize: typeSize + 'px', height: Math.round(typeSize * 1.4) + 'px', bottom: lineBottom + 2 + 'px' }"
        class="absolute inset-x-8 bg-transparent text-center leading-[1.4] caret-current outline-none placeholder:text-gray-400 disabled:cursor-not-allowed" @input="onType" />
      <span v-if="readonly && empty" class="pointer-events-none absolute inset-x-0 top-0 grid place-items-center text-[13px] text-gray-400" :style="{ bottom: lineBottom + 'px' }">Not signed</span>
    </div>
    <div v-if="!readonly" class="relative mt-2 flex flex-wrap items-center gap-1">
      <Btn v-if="allowType && !stored" data-mode variant="ghost" size="sm" :icon="m === 'type' ? 'edit' : 'keyboard'" :disabled="disabled" @click="toggleMode">{{ m === 'type' ? 'Draw instead' : 'Type instead' }}</Btn>
      <span v-if="stored" class="px-1 text-[12.5px] text-ink-3">On file. Clear it to sign again.</span>
      <span class="flex-1" />
      <span role="status" class="sr-only">{{ announce }}</span>
      <Btn v-if="m === 'draw' && !stored" variant="ghost" size="sm" icon="undo" :disabled="disabled || !count" @click="undo">Undo</Btn>
      <Btn data-clear variant="ghost" size="sm" icon="x" :disabled="disabled || empty" @click="clear">Clear</Btn>
    </div>
  </div>
</template>
