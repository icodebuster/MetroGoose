<script setup>
/**
 * The stack of figures at the foot of a quote, an invoice or a work order.
 * <TotalsBlock :subtotal="48217.35" discount="7.5%" deposit="50%" />
 * The common case is worked out for you: subtotal, discount, GST, total, deposit due and balance, each rounded to the cent.
 *   discount, deposit: a number is an amount in dollars; a string ending in % is a percentage (of the subtotal; of the total).
 *   gst-rate: 0.1 by default; 0 prints "GST free". inc-gst: the subtotal already includes GST, so the GST line shows the part inside the total.
 *   labels: rename any line, for example :labels="{ deposit: 'Deposit paid', balance: 'Balance due on bump in' }".
 * Or pass rows for any other stack: [{ label, value, hint, strong, negative, tone }].
 *   value: a number goes through format, a string prints as it is. strong: the grand total, larger and with a rule above it.
 *   negative: a deduction, shown with a minus sign. tone: green, amber, red, blue, violet, orange or teal colours the figure.
 *   hint: a small note after the label ("ex GST", "50%").
 * format: (number) => string; money with cents by default. size: sm | md (default) | lg. inverse: light text, for a dark bar.
 * label: the accessible name (default "Totals"). It fills its container unless you give it a width: class="ml-auto w-[320px]".
 * Slot: extra rows under the figures, each a <div> with a <dt> label and a <dd> figure. It receives { figures, format }.
 * Exposes figures: { subtotal, discount, net, gst, total, deposit, balance }. totalsOf() in totalsMath.js returns the same without the block.
 */
import { computed } from 'vue'
import { money } from '@/lib/format'
import { tone as toneOf } from '@/lib/tones'
import { totalsOf } from './totalsMath'
const props = defineProps({
  rows: Array,
  subtotal: { type: [Number, String], default: 0 },
  discount: { type: [Number, String], default: 0 },
  gstRate: { type: Number, default: 0.1 },
  deposit: { type: [Number, String], default: null },
  incGst: Boolean,
  labels: Object,
  format: Function,
  size: { type: String, default: 'md' },
  inverse: Boolean,
  label: { type: String, default: 'Totals' },
})

const fmt = (n) => (props.format ? props.format(n) : money(n, 2))
const figures = computed(() => totalsOf({ subtotal: props.subtotal, discount: props.discount, gstRate: props.gstRate, deposit: props.deposit, incGst: props.incGst }))
const pc = (n) => `${Number((n ?? 0).toFixed(4))}%`
const worked = computed(() => {
  const f = figures.value, rate = f.gstRate
  const L = { subtotal: 'Subtotal', discount: 'Discount', gst: 'GST', gstIncluded: 'Includes GST', total: 'Total', deposit: 'Deposit due', balance: 'Balance', ...props.labels }
  const out = [{ key: 'subtotal', label: L.subtotal, value: f.subtotal, hint: rate ? (f.incGst ? 'inc GST' : 'ex GST') : '' }]
  if (f.discount) out.push({ key: 'discount', label: L.discount, value: f.discount, negative: true, hint: f.discountPct != null ? pc(f.discountPct) : '' })
  if (!f.incGst) out.push({ key: 'gst', label: L.gst, value: f.gst, hint: rate ? pc(rate * 100) : 'free' })
  out.push({ key: 'total', label: L.total, value: f.total, strong: true, hint: rate ? 'inc GST' : '' })
  if (f.incGst) out.push({ key: 'gst', label: L.gstIncluded, value: f.gst, hint: pc(rate * 100) })
  if (f.deposit != null) {
    out.push({ key: 'deposit', label: L.deposit, value: f.deposit, hint: f.depositPct != null ? pc(f.depositPct) : '' })
    out.push({ key: 'balance', label: L.balance, value: f.balance, bold: true })
  }
  return out
})
// On a dark bar the figure tones need their light shades whatever the theme.
const INVERSE_TONE = { green: 'text-emerald-300', amber: 'text-amber-300', red: 'text-red-300', blue: 'text-blue-300', violet: 'text-violet-300', orange: 'text-orange-300', teal: 'text-brand-300', gray: 'text-nav-text' }
const list = computed(() => (props.rows || worked.value).map((r, i) => {
  const n = typeof r.value === 'number' && Number.isFinite(r.value) ? r.value : null
  const text = n == null ? (r.value == null ? '' : String(r.value)) : fmt(r.negative && n ? -Math.abs(n) : n)
  const ink = props.inverse ? (r.strong ? 'text-brand-300' : 'text-nav-strong') : 'text-ink'
  return { ...r, key: r.key || `${i}:${r.label}`, text, ink: r.tone ? (props.inverse ? INVERSE_TONE[r.tone] || ink : toneOf(r.tone).text) : ink }
}))
defineExpose({ figures })

const SIZE = {
  sm: { box: 'gap-y-1 text-[12.5px] leading-[18px]', strong: 'text-[15px] leading-5', hint: 'text-[11px]' },
  md: { box: 'gap-y-1.5 text-[13.5px] leading-5', strong: 'text-[18px] leading-6', hint: 'text-[11.5px]' },
  lg: { box: 'gap-y-2 text-[15px] leading-[22px]', strong: 'text-[22px] leading-7', hint: 'text-[12.5px]' },
}
const sz = computed(() => SIZE[props.size] || SIZE.md)
// Every row, the block's own and those from the slot, is a <div> with a <dt> and a <dd> and shares this layout.
// The full width is set at zero specificity (:where), so a width class on the component always wins.
const BOX = 'flex min-w-0 flex-col [:where(&)]:w-full [&>div]:flex [&>div]:items-baseline [&>div]:justify-between [&>div]:gap-4 [&_dt]:min-w-0 [&_dd]:num [&_dd]:shrink-0 [&_dd]:whitespace-nowrap [&_dd]:text-right'
// Slot rows take the plain colours from here; the block's own rows (.totals-row) carry theirs, so a tone can win.
const SLOT_ROWS = '[&>div:not(.totals-row)>dt]:text-ink-3 [&>div:not(.totals-row)>dd]:font-medium [&>div:not(.totals-row)>dd]:text-ink'
const SLOT_ROWS_INVERSE = '[&>div:not(.totals-row)>dt]:text-nav-text [&>div:not(.totals-row)>dd]:font-medium [&>div:not(.totals-row)>dd]:text-nav-strong'
</script>
<template>
  <dl :aria-label="label" :class="[BOX, sz.box, inverse ? SLOT_ROWS_INVERSE : SLOT_ROWS]">
    <div v-for="r in list" :key="r.key" :data-row="r.key" :class="['totals-row', r.strong && ['mt-1 border-t pt-2 first:mt-0 first:border-t-0 first:pt-0', inverse ? 'border-white/20' : 'border-line-strong']]">
      <dt :class="r.strong || r.bold ? ['font-semibold', inverse ? 'text-nav-strong' : 'text-ink'] : inverse ? 'text-nav-text' : 'text-ink-3'">
        {{ r.label }} <span v-if="r.hint" :class="['whitespace-nowrap font-normal', sz.hint, inverse ? 'text-nav-text' : 'text-ink-3']">{{ r.hint }}</span>
      </dt>
      <dd :class="[r.ink, r.strong ? ['font-semibold', sz.strong] : r.bold ? 'font-semibold' : 'font-medium']">{{ r.text }}</dd>
    </div>
    <slot :figures="figures" :format="fmt" />
  </dl>
</template>
