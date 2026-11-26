<script setup>
/**
 * A real, scannable QR code drawn as crisp SVG: a link to a work order on a crate, a quote link on a proposal, a check-in code.
 * <QrCode value="https://example.com/wo/WO-20057-014" :size="160" caption="Scan to open the work order" />
 * value: the text to carry (a URL, a code, any text; stored as UTF-8, so accents and other scripts are fine).
 * size: width and height in px, quiet zone included (default 160). It shrinks to fit a narrower container.
 * level: error correction. L survives 7% damage, M 15% (default), Q 25%, H 30%. A higher level makes a denser code for the same value.
 * quiet: the white margin in modules (default 4, which is what the standard asks for; many scanners fail under 2).
 * caption: a line under the code (#caption for markup). label: the accessible name (default "QR code: " and the value).
 * max-version: caps the grid (1 to 40, default 40). Version 10 is 57 modules across and still reads well printed at 25 mm.
 * Always black on white, in dark mode too. Scanners need the contrast, and many phones cannot read a light code on a dark ground.
 * The smallest grid that holds the value is picked for you. An empty value, or one too long for the level, shows a message
 * in place of the code, never a broken code.
 * Exposes svg(px?): the code as a standalone SVG string, for a download or a label layout; and info: { version, modules, level, mask, bytes, capacity }.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { qrEncode, qrPath, qrSvg, qrCapacity, QR_LEVELS } from './qrEncode'
const props = defineProps({
  value: { type: [String, Number], default: '' },
  size: { type: Number, default: 160 },
  level: { type: String, default: 'M' },
  quiet: { type: Number, default: 4 },
  caption: String,
  label: String,
  maxVersion: { type: Number, default: 40 },
})
const text = computed(() => String(props.value ?? ''))
const margin = computed(() => Math.max(0, Math.floor(props.quiet) || 0))
const lv = computed(() => (QR_LEVELS.includes(props.level) ? props.level : 'M'))
const result = computed(() => {
  if (!text.value) return { problem: 'No value to encode', detail: 'Give the code a link or some text.' }
  try { return { qr: qrEncode(text.value, { level: lv.value, maxVersion: props.maxVersion }) } } catch (e) {
    if (e.code !== 'too-long') throw e
    const most = qrCapacity(lv.value, props.maxVersion).toLocaleString('en-AU')
    return { problem: 'Too long for a QR code', detail: `${e.bytes.toLocaleString('en-AU')} bytes, and level ${lv.value} holds ${most}. Shorten the value${lv.value === 'L' ? '' : ' or lower the level'}.` }
  }
})
const qr = computed(() => result.value.qr || null)
const n = computed(() => (qr.value ? qr.value.size + margin.value * 2 : 0))
const path = computed(() => (qr.value ? qrPath(qr.value, margin.value) : ''))
const info = computed(() => (qr.value ? { version: qr.value.version, modules: qr.value.size, level: qr.value.level, mask: qr.value.mask, bytes: qr.value.bytes, capacity: qr.value.capacity } : null))
/** The code as a standalone SVG file, `px` pixels square (default: size). Empty when there is no code to draw. */
const svg = (px) => (qr.value ? qrSvg(qr.value, { quiet: margin.value, px: px || props.size }) : '')
defineExpose({ svg, info })
</script>
<template>
  <figure class="inline-flex max-w-full flex-col items-center gap-1.5 align-top" :style="{ width: (qr ? size : Math.max(size, 150)) + 'px' }">
    <svg v-if="qr" xmlns="http://www.w3.org/2000/svg" role="img" :aria-label="label || `QR code: ${text}`" :width="size" :height="size" :viewBox="`0 0 ${n} ${n}`"
      shape-rendering="crispEdges" class="block h-auto max-w-full rounded-[3px]" :data-version="qr.version" :data-modules="qr.size">
      <rect :width="n" :height="n" fill="white" /><path :d="path" fill="black" />
    </svg>
    <div v-else role="img" :aria-label="`${result.problem}. ${result.detail}`" :style="{ minHeight: size + 'px' }"
      class="flex w-full flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-line-strong bg-surface-2 p-3 text-center">
      <Icon name="alert-triangle" class="!size-5 text-amber-600 dark:text-amber-400" />
      <b class="text-[12.5px] font-semibold leading-4 text-ink">{{ result.problem }}</b>
      <span class="text-[11.5px] leading-4 text-ink-3">{{ result.detail }}</span>
    </div>
    <figcaption v-if="caption || $slots.caption" class="max-w-full text-center text-[12px] leading-4 text-ink-3"><slot name="caption">{{ caption }}</slot></figcaption>
  </figure>
</template>
