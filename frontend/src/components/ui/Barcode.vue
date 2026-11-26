<script setup>
/**
 * A Code 128 barcode drawn as SVG bars with the text under them: work order numbers, crate and asset tags, stock codes.
 * <Barcode value="WO-20057-014" />   <Barcode value="20057014" :height="40" :module="1" :show-text="false" />
 * value: letters, digits and punctuation (the printable ASCII characters, space to ~). Runs of digits are packed two to a
 *   symbol (code set C) wherever that makes the barcode shorter; the check character and the stop pattern are added for you.
 * height: the bars in px (default 56). module: the width of the thinnest bar in px (default 2). Print wants 2 or more; 1 is for a tight screen.
 * show-text (default on): the value in monospace under the bars, for when the scanner gives up and someone has to type it.
 * quiet: the white margin at each end in modules (default 10, the least the standard allows).
 * label: the accessible name (default "Barcode: " and the value).
 * Always black on white, in dark mode too: scanners need the contrast.
 * It never overflows: in a container narrower than the bars it scales down, and a hand scanner may then find them too fine.
 *   Shorten the value or lower module rather than squeezing a long code into a small space.
 * An empty value, or characters Code 128 cannot carry (accents, emoji, tabs), shows a message in place of the bars.
 * Exposes svg(): the barcode as a standalone SVG string; and info: { symbols, modules, width, check, runs }.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { code128, code128Bars } from './code128'
const props = defineProps({
  value: { type: [String, Number], default: '' },
  height: { type: Number, default: 56 },
  module: { type: Number, default: 2 },
  showText: { type: Boolean, default: true },
  quiet: { type: Number, default: 10 },
  label: String,
})
const text = computed(() => String(props.value ?? ''))
const result = computed(() => {
  try { return { code: code128(text.value) } } catch (e) {
    if (e.code === 'empty') return { problem: 'No value to encode', detail: 'Give the barcode a code to carry.' }
    if (e.code !== 'invalid') throw e
    const chars = e.chars.map((c) => (c.trim() && c >= ' ' ? `“${c}”` : 'a control character')).filter((c, i, a) => a.indexOf(c) === i)
    return { problem: `Code 128 cannot carry ${chars.slice(0, 4).join(', ')}${chars.length > 4 ? ' and more' : ''}`, detail: 'Use letters, digits and plain punctuation, or a QR code for any text.' }
  }
})
const code = computed(() => result.value.code || null)
const unit = computed(() => Math.max(0.5, Number(props.module) || 2))
const margin = computed(() => Math.max(0, Math.floor(props.quiet) || 0))
const FONT = 12, TEXT_GAP = 4, PAD = 6 // the text size, its distance from the bars, and the white above and below
const W = computed(() => (code.value ? (code.value.width + margin.value * 2) * unit.value : 0))
const H = computed(() => PAD + props.height + (props.showText ? TEXT_GAP + FONT + 2 : 0) + PAD)
const bars = computed(() => (code.value ? code128Bars(code.value.modules, margin.value).map((b) => `M${b.x * unit.value} ${PAD}h${b.w * unit.value}v${props.height}h-${b.w * unit.value}z`).join('') : ''))
// Monospace runs about 0.62 em a character with the spacing below: squeeze the text when it would be wider than the bars.
const squeeze = computed(() => { const room = W.value - 8, need = text.value.length * FONT * 0.68; return need > room ? Math.max(room, 8) : null })
const info = computed(() => (code.value ? { symbols: code.value.symbols, modules: code.value.width, width: W.value, check: code.value.check, runs: code.value.runs } : null))
const body = computed(() => {
  if (!code.value) return ''
  const label = props.showText ? `<text x="${W.value / 2}" y="${PAD + props.height + TEXT_GAP + FONT - 1}" text-anchor="middle" font-family="'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace" font-size="${FONT}" letter-spacing="0.6" fill="black"${squeeze.value ? ` textLength="${squeeze.value}" lengthAdjust="spacingAndGlyphs"` : ''} xml:space="preserve">${text.value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</text>` : ''
  return `<rect width="${W.value}" height="${H.value}" fill="white"/><path d="${bars.value}" fill="black"/>${label}`
})
/** The barcode as a standalone SVG file. Empty when there is nothing to draw. */
const svg = () => (code.value ? `<svg xmlns="http://www.w3.org/2000/svg" width="${W.value}" height="${H.value}" viewBox="0 0 ${W.value} ${H.value}">${body.value}</svg>` : '')
defineExpose({ svg, info })
</script>
<template>
  <svg v-if="code" xmlns="http://www.w3.org/2000/svg" role="img" :aria-label="label || `Barcode: ${text}`" :width="W" :height="H" :viewBox="`0 0 ${W} ${H}`"
    class="inline-block h-auto max-w-full rounded-[3px] align-top" :data-modules="code.width" :data-symbols="code.symbols">
    <rect :width="W" :height="H" fill="white" /><path :d="bars" fill="black" />
    <text v-if="showText" :x="W / 2" :y="PAD + height + TEXT_GAP + FONT - 1" text-anchor="middle" font-family="'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace" :font-size="FONT" letter-spacing="0.6" fill="black"
      :textLength="squeeze || undefined" :lengthAdjust="squeeze ? 'spacingAndGlyphs' : undefined" xml:space="preserve">{{ text }}</text>
  </svg>
  <div v-else role="img" :aria-label="`${result.problem}. ${result.detail}`" :style="{ minHeight: H + 'px' }"
    class="inline-flex w-full max-w-[280px] flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-line-strong bg-surface-2 p-3 text-center align-top">
    <Icon name="alert-triangle" class="!size-5 text-amber-600 dark:text-amber-400" />
    <b class="text-[12.5px] font-semibold leading-4 text-ink">{{ result.problem }}</b>
    <span class="text-[11.5px] leading-4 text-ink-3">{{ result.detail }}</span>
  </div>
</template>
