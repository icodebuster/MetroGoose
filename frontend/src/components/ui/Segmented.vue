<script setup>
/**
 * Segmented control. items: strings or [{ key, label, to, icon }].
 * With `to` the segments are links; otherwise v-model selects the key locally.
 * <Segmented v-model="view" :items="['List', 'Board', 'Calendar']" size="sm" />   brand: the selected segment is filled with the brand colour.
 * Never wider than its parent: when the items do not fit (a phone) it scrolls sideways, with no scrollbar, and keeps the selected segment in view.
 */
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ items: { type: Array, required: true }, active: String, size: { type: String, default: 'md' }, brand: Boolean })
const model = defineModel({ type: String })
const cur = ref(model.value ?? props.active)
watch(() => props.active, (v) => (cur.value = v))
watch(model, (v) => { if (v !== undefined) cur.value = v })
const norm = (t) => (typeof t === 'string' ? { key: t, label: t } : t)
const pick = (k) => { cur.value = k; model.value = k }

// It only becomes a scroll container while the items overflow, so a control that fits draws exactly as before
// (a scroll container would clip the selected segment's shadow). Scrolling moves the control, never the page.
const root = ref(null)
const over = ref(false)
function reveal() {
  const el = root.value, a = el?.querySelector('[aria-pressed="true"]')
  if (!a || el.scrollWidth <= el.clientWidth) return
  const r = a.getBoundingClientRect(), c = el.getBoundingClientRect()
  if (r.left < c.left) el.scrollLeft -= c.left - r.left + 12
  else if (r.right > c.right) el.scrollLeft += r.right - c.right + 12
}
function measure() { const el = root.value; if (!el) return; over.value = el.scrollWidth > el.clientWidth + 1; if (over.value) nextTick(reveal) }
let ro
onMounted(() => { measure(); if (window.ResizeObserver) { ro = new ResizeObserver(measure); ro.observe(root.value) } })
onBeforeUnmount(() => ro?.disconnect())
watch(cur, () => nextTick(reveal))
watch(() => props.items, () => nextTick(measure), { deep: true })
</script>
<template>
  <div ref="root" :class="['inline-flex max-w-full shrink-0 gap-0.5 rounded-[9px] border border-line bg-surface-3 p-[3px] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden', over && 'overflow-x-auto']">
    <component :is="t.to ? 'RouterLink' : 'button'" v-for="t in items.map(norm)" :key="t.key" :to="t.to" type="button" :aria-pressed="t.key === cur || undefined" @click="!t.to && pick(t.key)"
      :class="['inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md font-semibold [&_svg]:size-[15px]', size === 'sm' ? 'h-6 px-2.5 text-[12.5px]' : 'h-7 px-3 text-[13px]',
        t.key === cur ? (brand ? 'bg-brand-500 text-on-brand shadow-sm' : 'bg-surface text-ink shadow-sm dark:bg-line-strong') : 'text-ink-3 hover:text-ink']">
      <Icon v-if="t.icon" :name="t.icon" />{{ t.label }}
    </component>
  </div>
</template>
