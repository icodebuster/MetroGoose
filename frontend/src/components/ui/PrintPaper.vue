<script setup>
/**
 * A print preview: A4 sheets on a backdrop, with room for a toolbar above them. What is on the sheets is what prints.
 * <PrintPaper>one sheet of content</PrintPaper>
 * <PrintPaper ref="paper" :pages="chunks.length" orientation="landscape" foot="Acme Pty Ltd">
 *   <template #toolbar="{ printed }"><span>{{ printed }} pages</span><Btn variant="primary" icon="printer" @click="paper.print()">Print</Btn></template>
 *   <template #default="{ page, pages }">the rows of chunks[page - 1]</template>
 * </PrintPaper>
 * orientation: portrait (default) | landscape. A sheet is drawn at its true A4 size (210 x 297 mm), so lines break on screen where they will on paper.
 * pages: how many sheets (default 1). The default slot is rendered once per sheet with { page, pages }: you decide what goes on which.
 *   A sheet holding more than one page of content grows on screen and a dashed "Page break" line shows where the printer will cut it.
 *   Leave a few lines spare: a sheet filled to the last line can tip onto a second page on another printer or zoom level.
 * zoom: 'fit' (default) shrinks the sheets to the width there is and never enlarges them; a number (1, 0.75) fixes the scale,
 *   and the backdrop then scrolls sideways on a narrow screen.
 * foot: text at the bottom left of every sheet, with "Page 2 of 3" at the right. #footer="{ page, pages }" replaces that line.
 * fluid: a sheet is only as tall as its content (a slip, or a part shown on its own). label: accessible name of the preview.
 * #toolbar="{ pages, printed, scale }": controls above the sheets (orientation, options, Print). printed is how many pages will come
 *   out of the printer, which is more than pages when a sheet overflows. sticky keeps it at the top of its scroll container. It never prints.
 * Paper stays paper: in dark mode the sheets are still white with dark ink, because that is what comes out of the printer.
 *   Only the backdrop and the toolbar follow the theme. Inside a sheet the colour tokens (surface, ink, line, brand, nav) are
 *   pinned to their light values, so the Doc parts and anything written with tokens just work. Components that carry their own
 *   dark: colours (a Badge tone) do not know they are on paper: on a sheet keep to the Doc parts, plain text and tables.
 * Printing drops the toolbar, backdrop, shadows and gaps, and starts each sheet on a new A4 page in its orientation.
 *   The sheet's padding (48 px top and bottom, 56 px at the sides) becomes the page margin.
 * Exposes print(): prints these sheets alone, whatever else is on the screen; also printed and scale. Emits before-print and after-print.
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
const props = defineProps({
  orientation: { type: String, default: 'portrait' },
  pages: { type: Number, default: 1 },
  zoom: { type: [String, Number], default: 'fit' },
  foot: String,
  fluid: Boolean,
  sticky: Boolean,
  label: { type: String, default: 'Print preview' },
})
const emit = defineEmits(['before-print', 'after-print'])

const MM = 96 / 25.4 // CSS px per millimetre
const PAD_Y = 48 // the sheet's top and bottom padding (py-12), which is the page margin when printed
const landscape = computed(() => props.orientation === 'landscape')
const count = computed(() => Math.max(1, Math.floor(props.pages) || 1))
const pageW = computed(() => (landscape.value ? 297 : 210) * MM)
const bodyH = computed(() => (landscape.value ? 210 : 297) * MM - PAD_Y * 2) // room for content on one printed page

/* ---- measure: the room the backdrop leaves (for fit), and how many printed pages each sheet's content needs ---- */
const root = ref(null), scroller = ref(null), track = ref(null)
const room = ref(0), overflowing = ref(false), extra = ref([])
const sheets = []
function measure() {
  const el = scroller.value
  if (!el) return
  const cs = getComputedStyle(el)
  room.value = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
  overflowing.value = el.scrollWidth > el.clientWidth + 1
  // Height and width are read in the same units, so the ratio is right whatever the preview scale or the app zoom.
  const next = sheets.slice(0, count.value).map((s) => {
    const r = s?.getBoundingClientRect()
    if (!r?.width) return 0
    const content = (r.height * pageW.value) / r.width - PAD_Y * 2
    return Math.max(0, Math.ceil((content - 2) / bodyH.value) - 1)
  })
  if (next.join() !== extra.value.join()) extra.value = next
}
const ro = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(measure)
function setSheet(el, i) { sheets[i] = el; if (el) ro?.observe(el) }
onMounted(() => { measure(); ro?.observe(scroller.value); ro?.observe(track.value) })
const scale = computed(() => {
  if (props.zoom !== 'fit') return Math.min(2, Math.max(0.25, Number(props.zoom) || 1))
  return room.value > 0 ? Math.min(1, Math.floor((room.value / pageW.value) * 1000) / 1000) : 1
})
/** Pages that will come out of the printer: one per sheet, plus one for every page break inside a sheet. */
const printed = computed(() => count.value + extra.value.slice(0, count.value).reduce((a, b) => a + b, 0))

/* ---- print(): copy the sheets to the end of <body>, hide everything else for the print, then tidy up ---- */
let job = null
function finish() {
  if (!job) return
  window.removeEventListener('afterprint', finish)
  job.remove(); job = null
  document.documentElement.classList.remove('print-paper-solo')
  emit('after-print')
}
function print() {
  if (!root.value) return
  finish()
  emit('before-print')
  job = document.createElement('div')
  job.setAttribute('data-print-paper-job', '')
  for (const sheet of root.value.querySelectorAll('[data-print-sheet]')) job.appendChild(sheet.cloneNode(true))
  document.body.appendChild(job)
  document.documentElement.classList.add('print-paper-solo')
  window.addEventListener('afterprint', finish)
  window.print()
}
onBeforeUnmount(() => { ro?.disconnect(); finish() })
defineExpose({ print, printed, scale })
</script>
<template>
  <div ref="root" class="flex min-w-0 flex-col">
    <div v-if="$slots.toolbar" data-print-toolbar role="toolbar" :aria-label="`${label} options`"
      :class="['flex min-w-0 flex-wrap items-center gap-x-3 gap-y-2 border-b border-line bg-surface px-4 py-2.5 text-[13px] text-ink-2 print:hidden', sticky && 'sticky top-0 z-[5]']">
      <slot name="toolbar" :pages="count" :printed="printed" :scale="scale" />
    </div>
    <!-- relative: anything visually hidden inside a sheet stays inside this scroller instead of widening the page. -->
    <div ref="scroller" role="region" :aria-label="label" :tabindex="overflowing ? 0 : undefined"
      class="relative min-w-0 flex-1 overflow-x-auto bg-line p-4 scrollbar-thin focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand-500 sm:p-8 dark:bg-canvas print:overflow-visible print:bg-transparent print:p-0">
      <div ref="track" class="mx-auto flex w-max min-w-full flex-col items-center gap-6 print:block print:w-auto">
        <section v-for="page in count" :key="page" :ref="(el) => setSheet(el, page - 1)" :data-print-sheet="landscape ? 'landscape' : 'portrait'" :data-fluid="fluid || undefined"
          :aria-label="count > 1 ? `Page ${page} of ${count}` : undefined" :style="{ '--sheet-zoom': scale }"
          :class="['print-sheet relative flex shrink-0 flex-col rounded-[2px] border border-line bg-surface px-14 py-12 text-ink shadow-lg [zoom:var(--sheet-zoom)] print:break-after-page print:rounded-none print:border-0 print:shadow-none print:last:break-after-auto',
            landscape ? 'w-[297mm]' : 'w-[210mm]', !fluid && (landscape ? 'min-h-[210mm]' : 'min-h-[297mm]')]">
          <div class="min-w-0 flex-1"><slot :page="page" :pages="count" /></div>
          <div v-if="$slots.footer || foot || count > 1" data-print-foot class="mt-auto pt-7 text-[11px] text-ink-4">
            <slot name="footer" :page="page" :pages="count">
              <div class="flex justify-between gap-4"><span class="min-w-0">{{ foot }}</span><span class="shrink-0 whitespace-nowrap">Page {{ page }} of {{ count }}</span></div>
            </slot>
          </div>
          <!-- Where the printer will start another page, when this sheet holds more than one page of content. Screen only. -->
          <div v-for="k in extra[page - 1] || 0" :key="`break-${k}`" data-page-break aria-hidden="true" :style="{ top: `${PAD_Y + k * bodyH}px` }"
            class="pointer-events-none absolute inset-x-0 border-t border-dashed border-ink-3 print:hidden">
            <span class="absolute bottom-full right-3 mb-px rounded-sm bg-ink-2 px-1.5 text-[10px] font-semibold leading-4 text-surface">Page break</span>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
<style>
/*
 * Paper stays paper. In dark mode the tokens are re-pointed to dark values on <html>; a sheet points them back, so everything
 * on it draws as it will print. The neutrals are the light values from @theme in src/styles.css (keep the two in step);
 * the brand tints are mixed from brand-500 the way lib/theme.js does, so a custom brand colour still follows.
 */
.dark .print-sheet {
  color-scheme: light;
  --color-canvas: #F5F6F8;
  --color-surface: #FFFFFF;
  --color-surface-2: #F9FAFB;
  --color-surface-3: #F2F4F7;
  --color-line: #E5E7EB;
  --color-line-strong: #D0D5DD;
  --color-ink: #101828;
  --color-ink-2: #344054;
  --color-ink-3: #667085;
  --color-ink-4: #98A2B3;
  --color-nav: #0B1A28;
  --color-nav-2: #102539;
  --color-brand-50: color-mix(in oklab, var(--color-brand-500) 8%, white);
  --color-brand-100: color-mix(in oklab, var(--color-brand-500) 18%, white);
  --color-brand-200: color-mix(in oklab, var(--color-brand-500) 36%, white);
  --color-brand-300: color-mix(in oklab, var(--color-brand-500) 64%, white);
  --color-brand-400: color-mix(in oklab, var(--color-brand-500) 84%, white);
  --color-brand-600: color-mix(in oklab, var(--color-brand-500) 88%, black);
  --color-brand-700: color-mix(in oklab, var(--color-brand-500) 77%, black);
  --color-brand-800: color-mix(in oklab, var(--color-brand-500) 63%, black);
  --color-brand-900: color-mix(in oklab, var(--color-brand-500) 50%, black);
}

/*
 * Each sheet is its own A4 page in its own orientation. The page margin is the sheet's padding (py-12 px-14), so the printed
 * page matches the sheet on screen, and content that runs past one page keeps its margins on the next.
 */
@page print-paper-portrait { size: A4 portrait; margin: 48px 56px; }
@page print-paper-landscape { size: A4 landscape; margin: 48px 56px; }
[data-print-paper-job] { display: none; }
@media print {
  /* Paper is printed at its true size: undo the app's text-size zoom (set inline on <html>) and the preview scale. */
  html:has(.print-sheet) { zoom: 1 !important; }
  /* The page margins take over from the sheet's padding. */
  .print-sheet[data-print-sheet] { zoom: 1; width: auto; min-height: 0; padding: 0; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  /* Where the browser can give a sheet its own page, fill it (a hair under, so nothing spills) to keep the foot at the bottom. */
  @supports (page: auto) {
    .print-sheet[data-print-sheet="portrait"] { page: print-paper-portrait; min-height: calc(297mm - 96px - 1mm); }
    .print-sheet[data-print-sheet="landscape"] { page: print-paper-landscape; min-height: calc(210mm - 96px - 1mm); }
    .print-sheet[data-print-sheet][data-fluid] { min-height: 0; }
  }
  /* print(): only the copied sheets are on the page. */
  html.print-paper-solo body > :not([data-print-paper-job]) { display: none !important; }
  html.print-paper-solo [data-print-paper-job] { display: block; }
  html.print-paper-solo, html.print-paper-solo body { background: white !important; }
}
</style>
