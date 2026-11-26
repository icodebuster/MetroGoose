<script setup>
/**
 * Placeholder blocks shown while content loads.
 * <Skeleton :lines="3" />                    text lines, the last one shorter
 * <Skeleton variant="circle" size="40px" />  avatar
 * <Skeleton variant="rect" height="160px" /> image, chart or map
 * <Skeleton variant="card" />                preset: avatar, title and a paragraph
 * <Skeleton variant="row" :rows="5" :cols="4" />  preset: table rows (checkbox + columns)
 * animation: pulse (default) | shimmer | none. Both animations stop when the OS asks for reduced motion.
 * width / height / size take any CSS length. label is announced to screen readers (default "Loading").
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
const props = defineProps({
  variant: { type: String, default: 'text' },
  lines: { type: Number, default: 1 },
  rows: { type: Number, default: 3 },
  cols: { type: Number, default: 4 },
  width: String,
  height: String,
  size: { type: String, default: '40px' },
  animation: { type: String, default: 'pulse' },
  label: { type: String, default: 'Loading' },
})
// Line widths cycle so a paragraph looks natural; the last line is always short.
const LINE_W = ['100%', '94%', '97%', '89%', '92%']
const lineW = (i, n) => (n > 1 && i === n - 1 ? '62%' : LINE_W[i % LINE_W.length])
const COL_W = ['42%', '68%', '54%', '36%', '60%', '48%']

const root = ref(null)
const BASE = 'block rounded-md bg-line'
const SHIMMER = 'bg-[linear-gradient(90deg,var(--color-line)_30%,var(--color-surface-2)_50%,var(--color-line)_70%)] dark:bg-[linear-gradient(90deg,var(--color-line)_30%,var(--color-line-strong)_50%,var(--color-line)_70%)] bg-[length:300%_100%]'
const bone = (extra) => [BASE, props.animation === 'pulse' && 'motion-safe:animate-pulse', props.animation === 'shimmer' && SHIMMER, extra]

// Shimmer moves the gradient with the Web Animations API (no keyframes needed in the stylesheet).
let anims = []
function stop() { anims.forEach((a) => a.cancel()); anims = [] }
function run() {
  stop()
  if (props.animation !== 'shimmer' || !root.value?.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  anims = [...root.value.querySelectorAll('[data-bone]')].map((el) =>
    el.animate([{ backgroundPosition: '100% 0' }, { backgroundPosition: '0% 0' }], { duration: 1600, iterations: Infinity, easing: 'ease-in-out' }))
}
onMounted(run)
watch(() => [props.animation, props.variant, props.lines, props.rows, props.cols], run, { flush: 'post' })
onBeforeUnmount(stop)
</script>
<template>
  <div ref="root" role="status" :class="['min-w-0', variant === 'circle' ? 'inline-block shrink-0' : 'block w-full']" :style="variant !== 'circle' && width ? { maxWidth: width } : null">
    <span v-if="variant === 'circle'" data-bone :class="bone('!rounded-full')" :style="{ width: size, height: size }" />
    <span v-else-if="variant === 'rect'" data-bone :class="bone('!rounded-lg w-full')" :style="{ height: height || '120px' }" />

    <div v-else-if="variant === 'card'" class="rounded-xl border border-line bg-surface p-5">
      <div class="flex items-center gap-3">
        <span data-bone :class="bone('!rounded-full size-10 shrink-0')" />
        <div class="flex min-w-0 flex-1 flex-col gap-2">
          <span data-bone :class="bone('h-3.5 w-[46%]')" />
          <span data-bone :class="bone('h-3 w-[28%]')" />
        </div>
      </div>
      <div class="mt-5 flex flex-col gap-2.5">
        <span v-for="i in Math.max(lines, 3)" :key="i" data-bone :class="bone('h-3')" :style="{ width: lineW(i - 1, Math.max(lines, 3)) }" />
      </div>
      <div class="mt-5 flex gap-2">
        <span data-bone :class="bone('h-[22px] w-16 !rounded-full')" />
        <span data-bone :class="bone('h-[22px] w-20 !rounded-full')" />
      </div>
    </div>

    <div v-else-if="variant === 'row'" class="divide-y divide-line">
      <div v-for="r in rows" :key="r" class="flex items-center gap-4 px-4 py-3.5">
        <span data-bone :class="bone('size-4 shrink-0 !rounded')" />
        <span v-for="c in cols" :key="c" class="flex min-w-0 flex-1" :class="c === cols && cols > 1 && 'justify-end'">
          <span data-bone :class="bone('h-3')" :style="{ width: COL_W[(c + r) % COL_W.length] }" />
        </span>
      </div>
    </div>

    <div v-else class="flex flex-col gap-2.5 py-[3px]">
      <span v-for="i in lines" :key="i" data-bone :class="bone()" :style="{ width: lineW(i - 1, lines), height: height || '12px' }" />
    </div>
    <span class="sr-only">{{ label }}</span>
  </div>
</template>
