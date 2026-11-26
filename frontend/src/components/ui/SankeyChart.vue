<script setup>
/**
 * Flow between groups: where a total comes from on the left and where it goes on the right. Ribbons are as thick as their value.
 * <SankeyChart :nodes="[{ id: 'salary', label: 'Salary', column: 0 }, { id: 'rent', label: 'Rent', column: 1 }]"
 *   :links="[{ source: 'salary', target: 'rent', value: 2680 }]" :format="money" />
 * nodes: [{ id, label, column, tone? }]. column is 0-based, left to right; nodes stack in the order given.
 *   A node is as tall as the larger of what flows in and what flows out.
 * links: [{ source, target, value }] by node id. Links at zero, or with an unknown end, draw nothing. A link may skip a column.
 * Colour follows the source: a ribbon takes its source node's colour. Without a tone, first-column nodes take the series order
 *   in lib/charts (teal, violet, amber, blue, orange, then gray); nodes in later columns are gray unless they carry a tone.
 *   green and red are for nodes that mean good or bad (saved, overspent).
 * format: (n) => string for values (whole dollars by default). height: px; the chart grows when a column has too many nodes to label.
 * label: the accessible name. empty-text shows when no link has a value.
 * Hover a node or a ribbon to read its flows. Tab moves through the nodes, Esc clears. Screen readers get the links as a table.
 * On a narrow screen the chart keeps a readable width and scrolls sideways inside its own box.
 */
import { computed, ref } from 'vue'
import { SERIES, SERIES_CLASS, seriesClass, TIP, tipLeft, useWidth } from '@/lib/charts'
import { money } from '@/lib/format'

const props = defineProps({
  nodes: { type: Array, required: true },
  links: { type: Array, default: () => [] },
  format: Function,
  height: { type: Number, default: 360 },
  label: String,
  emptyText: { type: String, default: 'No data yet' },
})
const { el, width: boxW } = useWidth()
const fmt = (v) => (props.format ? props.format(v) : money(v))

const NODE_W = 12, GAP = 14, MIN_H = 3, PAD_Y = 10, ROW = 26, CHAR = 6.3

/* ---- the graph: known nodes, positive links, totals in and out ---- */
const graph = computed(() => {
  const byId = new Map()
  const firstCol = props.nodes.filter((n) => (n.column || 0) === 0)
  props.nodes.forEach((n) => {
    const column = Math.max(0, Math.round(Number(n.column) || 0))
    const i = firstCol.indexOf(n)
    const tone = n.tone && SERIES_CLASS[n.tone] ? n.tone : column === 0 ? SERIES[i] || 'gray' : 'gray'
    byId.set(n.id, { id: n.id, label: String(n.label ?? n.id), column, tone, cls: seriesClass(tone).text, bg: seriesClass(tone).bg, in: 0, out: 0, ins: [], outs: [] })
  })
  const links = []
  props.links.forEach((l, i) => {
    const s = byId.get(l.source), t = byId.get(l.target), value = Number(l.value) || 0
    if (!s || !t || value <= 0 || s === t) return
    const link = { key: i, s, t, value }
    s.out += value; s.outs.push(link)
    t.in += value; t.ins.push(link)
    links.push(link)
  })
  const nodes = [...byId.values()].filter((n) => n.in || n.out)
  nodes.forEach((n) => { n.value = Math.max(n.in, n.out) })
  const cols = []
  nodes.forEach((n) => (cols[n.column] = cols[n.column] || []).push(n))
  return { nodes, links, cols: [...cols].map((c) => c || []) }
})
const empty = computed(() => !graph.value.links.length)
const colCount = computed(() => Math.max(1, graph.value.cols.length))

/* ---- size: a readable minimum width (the box scrolls sideways under it) and room for every label ---- */
const minW = computed(() => (colCount.value <= 2 ? 340 : 340 + (colCount.value - 2) * 190))
const W = computed(() => Math.max(boxW.value, minW.value))
const H = computed(() => Math.max(props.height, Math.max(0, ...graph.value.cols.map((c) => c.length)) * ROW + PAD_Y * 2))
/** Labels of the first and last column sit outside the nodes, in these side margins. */
const side = computed(() => Math.round(Math.max(104, Math.min(190, W.value * 0.24))))
const x0 = computed(() => side.value)
const x1 = computed(() => W.value - side.value - NODE_W)
const colX = (c) => (colCount.value === 1 ? x0.value : x0.value + ((x1.value - x0.value) * c) / (colCount.value - 1))

/* ---- layout: one scale for every column, nodes stacked and centred, ribbons ordered so they cross as little as possible ---- */
const layout = computed(() => {
  const { cols, links, nodes } = graph.value
  if (!links.length) return { nodes: [], links: [] }
  const avail = H.value - PAD_Y * 2
  const used = (col, k) => col.reduce((t, n) => t + Math.max(MIN_H, n.value * k), 0) + GAP * (col.length - 1)
  // The largest scale at which every column still fits: small nodes keep a minimum height, so search for it.
  let lo = 0, hi = Math.min(...cols.filter((c) => c.length).map((c) => avail / c.reduce((t, n) => t + n.value, 0)))
  for (let i = 0; i < 40; i++) { const mid = (lo + hi) / 2; cols.every((c) => used(c, mid) <= avail) ? (lo = mid) : (hi = mid) }
  const k = lo
  cols.forEach((col, c) => {
    let y = PAD_Y + Math.max(0, (avail - used(col, k)) / 2)
    col.forEach((n) => { n.x = colX(c); n.y = y; n.h = Math.max(MIN_H, n.value * k); y += n.h + GAP })
  })
  nodes.forEach((n) => {
    let a = n.y
    ;[...n.outs].sort((p, q) => p.t.y - q.t.y).forEach((l) => { l.w = Math.max(1, l.value * k); l.y0 = a; a += l.value * k })
    let b = n.y
    ;[...n.ins].sort((p, q) => p.s.y - q.s.y).forEach((l) => { l.y1 = b; b += l.value * k })
  })
  const out = links.map((l) => {
    const xa = l.s.x + NODE_W, xb = l.t.x, xm = (xa + xb) / 2
    return {
      key: l.key, s: l.s, t: l.t, value: l.value, cls: l.s.cls,
      d: `M${xa} ${l.y0}C${xm} ${l.y0} ${xm} ${l.y1} ${xb} ${l.y1}V${l.y1 + l.w}C${xm} ${l.y1 + l.w} ${xm} ${l.y0 + l.w} ${xa} ${l.y0 + l.w}Z`,
      mx: xm, my: (l.y0 + l.y1 + l.w) / 2,
    }
  })
  return { nodes, links: out }
})

/* ---- labels: outside the nodes in the first and last column, beside them in between; the name is cut to fit, the value never is ---- */
const labels = computed(() => {
  const last = colCount.value - 1
  const gap = colCount.value > 1 ? (x1.value - x0.value) / (colCount.value - 1) : 0
  return layout.value.nodes.map((n) => {
    const outside = n.column === 0 || n.column === last
    const left = n.column === 0 && colCount.value > 1
    const room = outside ? side.value - 12 : Math.max(60, gap - NODE_W - 24)
    const value = fmt(n.value)
    const fit = Math.max(3, Math.floor((room - value.length * CHAR - 8) / CHAR))
    const name = n.label.length > fit ? n.label.slice(0, Math.max(1, fit - 1)).trimEnd() + '…' : n.label
    return { id: n.id, name, value, x: left ? n.x - 8 : n.x + NODE_W + 8, y: n.y + n.h / 2, anchor: left ? 'end' : 'start', halo: !outside }
  })
})

/* ---- hover and keyboard read-out ---- */
const active = ref(null) // { node } or { link }
const setNode = (n) => (active.value = { node: n.id })
const setLink = (l) => (active.value = { link: l.key })
const clear = () => (active.value = null)
const linkOn = (l) => !active.value || (active.value.link != null ? active.value.link === l.key : l.s.id === active.value.node || l.t.id === active.value.node)
const nodeOn = (n) => {
  const a = active.value
  if (!a) return true
  if (a.node != null) return n.id === a.node || n.ins.some((l) => l.s.id === a.node) || n.outs.some((l) => l.t.id === a.node)
  const l = graph.value.links.find((x) => x.key === a.link)
  return !!l && (l.s === n || l.t === n)
}
const share = (part, whole) => (whole ? Math.round((part / whole) * 100) + '%' : '')
const TIP_W = 220
const tip = computed(() => {
  const a = active.value
  if (!a || empty.value) return null
  if (a.link != null) {
    const l = layout.value.links.find((x) => x.key === a.link)
    if (!l) return null
    return { title: `${l.s.label} to ${l.t.label}`, total: fmt(l.value), bg: l.s.bg, rows: [{ label: `Share of ${l.s.label}`, value: share(l.value, l.s.out) }, { label: `Share of ${l.t.label}`, value: share(l.value, l.t.in) }], x: l.mx, y: l.my, gap: 14 }
  }
  const n = layout.value.nodes.find((x) => x.id === a.node)
  if (!n) return null
  const flows = n.outs.length ? n.outs.map((l) => ({ label: `To ${l.t.label}`, value: fmt(l.value), v: l.value })) : n.ins.map((l) => ({ label: `From ${l.s.label}`, value: fmt(l.value), v: l.value }))
  flows.sort((p, q) => q.v - p.v)
  const rows = flows.slice(0, 6)
  if (flows.length > 6) rows.push({ label: `${flows.length - 6} more`, value: fmt(flows.slice(6).reduce((t, f) => t + f.v, 0)) })
  return { title: n.label, total: fmt(n.value), bg: n.bg, rows, x: n.x + NODE_W / 2, y: n.y + n.h / 2, gap: NODE_W / 2 + 10 }
})
const tipStyle = computed(() => (tip.value ? { width: TIP_W + 'px', left: tipLeft(tip.value.x, TIP_W, W.value, tip.value.gap) + 'px', top: Math.max(4, Math.min(tip.value.y - 24, H.value - 44 - tip.value.rows.length * 20)) + 'px' } : {}))
const nodeAria = (n) => {
  const parts = [...n.ins.map((l) => `${fmt(l.value)} from ${l.s.label}`), ...n.outs.map((l) => `${fmt(l.value)} to ${l.t.label}`)]
  return `${n.label}, ${fmt(n.value)}. ${parts.join(', ')}`
}
const aria = computed(() => props.label || (empty.value ? props.emptyText : `Flow chart of ${graph.value.links.length} flows between ${graph.value.nodes.length} groups. Tab through the groups to read them.`))
const table = computed(() => [...graph.value.links].sort((a, b) => b.value - a.value))
</script>
<template>
  <div class="w-full min-w-0">
    <!-- The box follows its parent; the drawing inside keeps a readable minimum width and scrolls sideways here, never the page. -->
    <div ref="el" class="scrollbar-thin relative w-full overflow-x-auto overflow-y-hidden rounded-md" role="group" :aria-label="aria" @keydown.esc="clear">
      <div class="relative" :style="{ width: W + 'px', height: H + 'px' }">
        <svg :width="W" :height="H" :viewBox="`0 0 ${W} ${H}`" class="absolute left-0 top-0 block select-none" @pointerleave="clear">
          <template v-if="!empty">
            <path v-for="l in layout.links" :key="l.key" :d="l.d" fill="currentColor" aria-hidden="true"
              :class="[l.cls, 'transition-opacity duration-150 motion-reduce:transition-none', active ? (linkOn(l) ? 'opacity-60' : 'opacity-10') : 'opacity-30']"
              @pointerenter="setLink(l)" @pointerdown="setLink(l)" />
            <g v-for="n in layout.nodes" :key="n.id" tabindex="0" role="img" :aria-label="nodeAria(n)" class="cursor-default outline-none [&:focus-visible>rect:last-child]:stroke-ink"
              @pointerenter="setNode(n)" @pointerdown="setNode(n)" @focus="setNode(n)" @blur="clear">
              <!-- a wider invisible target so thin nodes are easy to hover -->
              <rect :x="n.x - 4" :y="n.y - 3" :width="NODE_W + 8" :height="n.h + 6" fill="transparent" stroke="none" />
              <rect :x="n.x" :y="n.y" :width="NODE_W" :height="n.h" rx="2" fill="currentColor" stroke-width="1.5"
                :class="[n.cls, 'stroke-transparent transition-opacity duration-150 motion-reduce:transition-none', !nodeOn(n) && 'opacity-30']" />
            </g>
            <text v-for="t in labels" :key="t.id" :x="t.x" :y="t.y" dy="0.34em" :text-anchor="t.anchor" aria-hidden="true"
              :class="['pointer-events-none text-[12px] transition-opacity duration-150 motion-reduce:transition-none', t.halo && 'stroke-surface [paint-order:stroke] [stroke-linejoin:round] [stroke-width:3px]', active && !nodeOn(layout.nodes.find((n) => n.id === t.id)) && 'opacity-40']">
              <tspan class="fill-ink-2 font-medium">{{ t.name }}</tspan><tspan dx="6" class="num fill-ink-3">{{ t.value }}</tspan>
            </text>
          </template>
        </svg>
        <div v-if="empty" class="absolute inset-0 grid place-items-center text-[13px] text-ink-3">{{ emptyText }}</div>
        <div v-if="tip" :class="TIP" :style="tipStyle" aria-hidden="true">
          <div class="flex items-center justify-between gap-3">
            <span class="flex min-w-0 items-center gap-1.5 font-semibold text-ink"><i :class="['size-2 shrink-0 rounded-[2px]', tip.bg]" /><span class="truncate">{{ tip.title }}</span></span>
            <span class="num shrink-0 font-semibold text-ink">{{ tip.total }}</span>
          </div>
          <div v-for="r in tip.rows" :key="r.label" class="mt-1 flex items-center justify-between gap-3 text-ink-3">
            <span class="truncate">{{ r.label }}</span><span class="num shrink-0 text-ink-2">{{ r.value }}</span>
          </div>
        </div>
      </div>
    </div>
    <!-- A table ignores the 1px width of sr-only, so the wrapper carries it. -->
    <div v-if="!empty" class="sr-only">
      <table>
        <caption>{{ label || 'Flows' }}</caption>
        <thead><tr><th scope="col">From</th><th scope="col">To</th><th scope="col">Amount</th></tr></thead>
        <tbody><tr v-for="l in table" :key="l.key"><td>{{ l.s.label }}</td><td>{{ l.t.label }}</td><td>{{ fmt(l.value) }}</td></tr></tbody>
      </table>
    </div>
  </div>
</template>
