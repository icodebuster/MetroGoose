/**
 * Shared chart helpers: the series colours, axis ticks, number formatting and a width observer.
 *
 * Series colours. SERIES is the fixed order charts assign to series that carry no tone of their own:
 * teal (brand), violet, amber, blue, orange, then gray for "Other". The order is checked for colour-blind
 * separation between neighbours in light and dark mode, so assign in sequence and never cycle past the end:
 * a seventh series folds into gray. green and red are status tones: use them only when the series means
 * good or bad (won / lost), never as "series 4", and never green beside teal (the two are too close to tell apart).
 * Marks are drawn with currentColor (the `text` class) in SVG, or with the `bg` class in HTML.
 * `on` is the text colour for a label printed inside a filled mark.
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'

export const SERIES = ['teal', 'violet', 'amber', 'blue', 'orange', 'gray']
export const SERIES_CLASS = {
  teal: { text: 'text-brand-500', bg: 'bg-brand-500', on: 'text-on-brand' },
  violet: { text: 'text-violet-500', bg: 'bg-violet-500', on: 'text-white' },
  amber: { text: 'text-amber-600', bg: 'bg-amber-600', on: 'text-white' },
  blue: { text: 'text-blue-500', bg: 'bg-blue-500', on: 'text-white' },
  orange: { text: 'text-orange-600', bg: 'bg-orange-600', on: 'text-white' },
  gray: { text: 'text-gray-400 dark:text-gray-500', bg: 'bg-gray-400 dark:bg-gray-500', on: 'text-gray-900 dark:text-white' },
  green: { text: 'text-emerald-500', bg: 'bg-emerald-500', on: 'text-white' },
  red: { text: 'text-red-500', bg: 'bg-red-500', on: 'text-white' },
}
/** Tone of series `i`: its own `tone`, else the next colour in SERIES (gray once they run out). */
export const seriesTone = (s, i) => (s?.tone && SERIES_CLASS[s.tone] ? s.tone : SERIES[i] || 'gray')
export const seriesClass = (tone) => SERIES_CLASS[tone] || SERIES_CLASS.gray

/** The hover read-out shared by the charts (an absolutely placed box inside the chart's relative wrapper). */
export const TIP = 'pointer-events-none absolute z-10 min-w-[120px] max-w-[240px] rounded-lg border border-line bg-surface px-2.5 py-2 text-[12px] leading-4 shadow-lg'

/** 1284 -> "1,284", 12940 -> "12.9K", 4200000 -> "4.2M". */
export function compact(n) {
  const v = Number(n) || 0, a = Math.abs(v)
  const cut = (x, unit) => (Math.round(x * 10) / 10).toString().replace(/\.0$/, '') + unit
  if (a >= 1e9) return cut(v / 1e9, 'B')
  if (a >= 1e6) return cut(v / 1e6, 'M')
  if (a >= 1e4) return cut(v / 1e3, 'K')
  return (Math.round(v * 100) / 100).toLocaleString('en-AU')
}

/**
 * A clean value axis from 0 (or `min`) to at least `max`: steps of 1, 2, 2.5 or 5 times a power of ten.
 * niceTicks(830000) -> { max: 1000000, ticks: [0, 250000, 500000, 750000, 1000000] }
 */
export function niceTicks(max, count = 4, min = 0) {
  const span = Math.max(Number(max) - min, 0) || 1
  const raw = span / count
  const mag = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw - 1e-9) || 10 * mag
  const top = min + Math.ceil(span / step - 1e-9) * step
  const ticks = []
  for (let v = min; v <= top + step / 1e6; v += step) ticks.push(Math.round(v * 1e6) / 1e6)
  return { max: top, ticks, step }
}

/** Path of a bar with a rounded data end (top) and a square baseline. */
export function barPath(x, y, w, h, r = 4) {
  if (h <= 0 || w <= 0) return ''
  const k = Math.min(r, w / 2, h)
  return `M${x} ${y + h}V${y + k}Q${x} ${y} ${x + k} ${y}H${x + w - k}Q${x + w} ${y} ${x + w} ${y + k}V${y + h}Z`
}

/** Width of an element in CSS px, kept current with a ResizeObserver. Returns { el, width }. */
export function useWidth(fallback = 560) {
  const el = ref(null)
  const width = ref(fallback)
  let ro = null
  onMounted(() => {
    if (!el.value) return
    const w = el.value.clientWidth
    if (w) width.value = w
    if (typeof ResizeObserver === 'undefined') return
    ro = new ResizeObserver(([e]) => { const n = Math.round(e.contentRect.width); if (n) width.value = n })
    ro.observe(el.value)
  })
  onBeforeUnmount(() => ro?.disconnect())
  return { el, width }
}

/** Rough text width in px at the 11.5px axis size, for deciding how many labels fit. */
export const textWidth = (s, px = 6.4) => String(s ?? '').length * px

/** Left edge of a hover read-out `tipW` wide beside the point at `x`, inside a chart `W` wide: right of the point, or left when it would run out. */
export function tipLeft(x, tipW, W, gap = 12) {
  const right = x + gap
  const left = right + tipW <= W ? right : x - gap - tipW
  return Math.max(0, Math.min(left, W - tipW))
}

/**
 * The zone a value falls in, for meters and gauges that change colour by threshold.
 * zones: [{ to, tone, label? }] in ascending order; a zone covers values below its `to`, and the last one needs no `to`.
 * zoneOf(82, [{ to: 70, tone: 'red' }, { to: 90, tone: 'amber' }, { tone: 'green' }]) -> the amber zone
 */
export const zoneOf = (v, zones) => (Array.isArray(zones) && zones.length ? zones.find((z) => z.to == null || v < z.to) || zones[zones.length - 1] : null)
