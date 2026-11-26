<script setup>
/**
 * Vertical navigation menu for a sidebar or a settings column.
 * <NavList v-model="section" :items="items" label="Workspace settings" @select="(item) => ..." />
 * items: [{ key, label, icon?, to? | href?, count?, badge?, disabled?, children? }], { heading: 'Sales' } for a section label
 *   and '-' for a divider. count: a number in a pill on the right (over 99 shows 99+). badge: short text ("New"), or { label, tone }
 *   with a tone from tones.js. children: one level of items under a parent; the parent opens and closes them and is never the page itself.
 * v-model: key of the current item. Items with `to` are router links and the list follows the route by itself (the longest
 *   matching path wins); items with `href` are plain links (add target: '_blank' for a new tab); the rest are buttons that set v-model.
 *   The current item carries aria-current="page", and its parent opens by itself.
 * v-model:expanded: keys of the open parents (leave it off and the list keeps track itself).
 * collapsed: icons only. Each label becomes a tooltip, a count becomes a dot, headings become a short rule, and a parent
 *   opens its children in a small panel beside it. Items without an icon show their first letter. The parent sets the width.
 * size: md (default) | sm. wrap: long labels wrap onto more lines; without it they are cut with an ellipsis.
 * label: the accessible name of the navigation. Emits select(item) when an item is chosen.
 * Keyboard: Tab enters the list once, then Up / Down / Home / End move, Right opens a parent (or steps into it), Left closes it
 *   (or goes back to the parent), Enter activates.
 */
import { computed, getCurrentInstance, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import Tooltip from './Tooltip.vue'
import { tone } from '@/lib/tones'
import { currentZoom } from '@/lib/display'
const props = defineProps({
  items: { type: Array, required: true },
  collapsed: Boolean,
  size: { type: String, default: 'md' },
  wrap: Boolean,
  label: { type: String, default: 'Navigation' },
})
const active = defineModel({ type: [String, Number], default: null })
const expanded = defineModel('expanded', { type: Array, default: () => [] })
const emit = defineEmits(['select'])
const uid = 'nav-' + useId()
const root = ref(null)

/* ---- structure ---- */
const rows = computed(() => props.items.map((it, i) => {
  if (it === '-' || it == null) return { kind: 'divider', id: 'd' + i }
  if (it.heading != null && it.key == null) return { kind: 'heading', id: 'h' + i, text: it.heading }
  return { kind: 'item', id: 'k' + it.key, item: it, kids: it.children || [] }
}))
const parentOf = computed(() => {
  const m = new Map()
  rows.value.forEach((r) => r.kind === 'item' && r.kids.forEach((c) => m.set(c.key, r.item.key)))
  return m
})

/* ---- the current item: the route when items are router links, v-model otherwise ---- */
const inst = getCurrentInstance()
const routeKey = computed(() => {
  const px = inst?.proxy, path = px?.$route?.path
  if (!path) return null
  let best = null, len = -1
  const test = (it) => {
    if (!it.to || it.disabled) return
    let p = it.to
    if (typeof p !== 'string') { try { p = px.$router.resolve(p).path } catch { return } }
    p = p.split(/[?#]/)[0]
    if ((path === p || path.startsWith(p.replace(/\/$/, '') + '/')) && p.length > len) { best = it.key; len = p.length }
  }
  rows.value.forEach((r) => { if (r.kind === 'item') { test(r.item); r.kids.forEach(test) } })
  return best
})
const current = computed(() => routeKey.value ?? active.value)
watch(routeKey, (k) => { if (k != null && k !== active.value) active.value = k }, { immediate: true })
const isCurrent = (it) => it.key === current.value
const holdsCurrent = (it) => parentOf.value.get(current.value) === it.key

/* ---- open and close ---- */
const isOpen = (key) => expanded.value.includes(key)
function setOpen(key, open) {
  if (open === isOpen(key)) return
  expanded.value = open ? [...expanded.value, key] : expanded.value.filter((k) => k !== key)
}
// The parent of the current item opens by itself, so the current page is never hidden.
watch(current, (k) => { const p = parentOf.value.get(k); if (p != null) setOpen(p, true) }, { immediate: true })

/* ---- what an item renders as ---- */
const tagOf = (it) => (it.disabled || (!it.to && !it.href) ? 'button' : it.to ? 'RouterLink' : 'a')
function bind(it) {
  if (it.disabled) return { type: 'button', disabled: true }
  if (it.to) return { to: it.to }
  if (it.href) return { href: it.href, target: it.target, rel: it.target === '_blank' ? 'noopener' : undefined }
  return { type: 'button' }
}
const countText = (c) => (typeof c === 'number' && c > 99 ? '99+' : c)
const badgeOf = (it) => (it.badge == null || it.badge === '' ? null : typeof it.badge === 'object' ? it.badge : { label: it.badge, tone: 'teal' })
const tipText = (it) => (it.count != null ? `${it.label} (${it.count})` : it.label)
const initial = (it) => String(it.label || '?').trim().charAt(0).toUpperCase()

/* ---- choosing ---- */
function pick(it, e) {
  if (it.disabled) return
  if (it.children?.length) {
    if (props.collapsed) fly.value?.key === it.key ? closeFly() : openFly(it, e?.currentTarget, e?.detail === 0)
    else setOpen(it.key, !isOpen(it.key))
    return
  }
  if (!it.to && !it.href) active.value = it.key
  emit('select', it)
  if (fly.value) closeFly(true)
}

/* ---- keyboard: one Tab stop, arrows move ---- */
const order = computed(() => {
  const out = []
  rows.value.forEach((r) => {
    if (r.kind !== 'item' || r.item.disabled) return
    out.push({ key: r.item.key, parent: null, kids: r.kids.length > 0 })
    if (!props.collapsed && r.kids.length && isOpen(r.item.key)) r.kids.forEach((c) => !c.disabled && out.push({ key: c.key, parent: r.item.key, kids: false }))
  })
  return out
})
const focusKey = ref(null)
const tabKey = computed(() => {
  const has = (k) => order.value.some((o) => o.key === k)
  if (has(focusKey.value)) return focusKey.value
  if (has(current.value)) return current.value
  const p = parentOf.value.get(current.value)
  return has(p) ? p : order.value[0]?.key
})
const elFor = (key, scope = root.value) => scope?.querySelector(`[data-nav-key="${CSS.escape(String(key))}"]`)
function focusItem(key) { focusKey.value = key; nextTick(() => elFor(key)?.focus()) }
function onFocusIn(e) {
  const k = e.target.closest?.('[data-nav-key]')?.dataset.navKey
  const o = order.value.find((x) => String(x.key) === k)
  if (o) focusKey.value = o.key
}
function onKey(e) {
  if (e.ctrlKey || e.metaKey || e.altKey) return
  const k = e.target.closest?.('[data-nav-key]')?.dataset.navKey
  const list = order.value, i = list.findIndex((x) => String(x.key) === k)
  if (i < 0) return
  const o = list[i]
  let to = null
  if (e.key === 'ArrowDown') to = list[i + 1]
  else if (e.key === 'ArrowUp') to = list[i - 1]
  else if (e.key === 'Home') to = list[0]
  else if (e.key === 'End') to = list[list.length - 1]
  else if (e.key === 'ArrowRight') {
    if (!o.kids) return
    e.preventDefault()
    if (props.collapsed) { const it = rows.value.find((r) => r.item?.key === o.key).item; if (fly.value?.key !== o.key) openFly(it, e.target.closest('[data-nav-key]'), true) }
    else if (!isOpen(o.key)) setOpen(o.key, true)
    else if (list[i + 1]?.parent === o.key) focusItem(list[i + 1].key)
    return
  } else if (e.key === 'ArrowLeft') {
    if (o.kids && !props.collapsed && isOpen(o.key)) { e.preventDefault(); setOpen(o.key, false) }
    else if (o.parent != null) { e.preventDefault(); focusItem(o.parent) }
    return
  } else return
  e.preventDefault()
  if (to) focusItem(to.key)
}

/* ---- collapsed: a parent's children open in a panel beside its icon ---- */
const fly = ref(null) // { key, label, kids, style }
const flyEl = ref(null)
let flyTrigger = null
function placeFly() {
  if (!flyTrigger || !fly.value) return
  const z = currentZoom(), r = flyTrigger.getBoundingClientRect(), p = flyEl.value?.getBoundingClientRect()
  const vw = window.innerWidth / z, vh = window.innerHeight / z, w = (p?.width || 200) / z, h = (p?.height || 120) / z
  let left = r.right / z + 8
  if (left + w > vw - 8) left = Math.max(8, r.left / z - w - 8)
  const top = Math.max(8, Math.min(r.top / z, vh - h - 8))
  fly.value = { ...fly.value, style: { left: left + 'px', top: top + 'px' } }
}
function onDocDown(e) { if (!flyEl.value?.contains(e.target) && !flyTrigger?.contains(e.target)) closeFly() }
function onDocKey(e) { if (e.key === 'Escape' && fly.value) { e.stopPropagation(); closeFly(true) } }
function openFly(it, el, viaKeyboard) {
  if (!el) return
  flyTrigger = el
  fly.value = { key: it.key, label: it.label, kids: it.children, style: { left: '0px', top: '0px', opacity: 0 } }
  document.addEventListener('pointerdown', onDocDown, true)
  document.addEventListener('keydown', onDocKey, true)
  window.addEventListener('resize', closeFly)
  window.addEventListener('scroll', placeFly, true)
  nextTick(() => {
    placeFly()
    if (viaKeyboard) (flyEl.value?.querySelector('[aria-current]') || flyEl.value?.querySelector('[data-nav-key]:not(:disabled)'))?.focus()
  })
}
function closeFly(refocus) {
  if (!fly.value) return
  const back = refocus === true || flyEl.value?.contains(document.activeElement)
  fly.value = null
  document.removeEventListener('pointerdown', onDocDown, true)
  document.removeEventListener('keydown', onDocKey, true)
  window.removeEventListener('resize', closeFly)
  window.removeEventListener('scroll', placeFly, true)
  if (back) flyTrigger?.focus()
  flyTrigger = null
}
function onFlyKey(e) {
  const els = [...flyEl.value.querySelectorAll('[data-nav-key]:not(:disabled)')], i = els.indexOf(document.activeElement)
  const go = { ArrowDown: els[i + 1] || els[0], ArrowUp: els[i - 1] || els[els.length - 1], Home: els[0], End: els[els.length - 1] }[e.key]
  if (go) { e.preventDefault(); go.focus() }
  else if (e.key === 'ArrowLeft') { e.preventDefault(); closeFly(true) }
  else if (e.key === 'Tab') closeFly(true)
}
watch(() => props.collapsed, () => closeFly())
onBeforeUnmount(() => closeFly())

/* ---- looks ---- */
const SIZE = {
  md: { item: 'min-h-9 gap-2.5 px-2.5 py-[7px] text-[13.5px] leading-[20px]', child: 'min-h-8 gap-2 px-2.5 py-1.5 text-[13px] leading-[18px]', tile: 'size-9', rule: 'ml-[17px]' },
  sm: { item: 'min-h-8 gap-2 px-2 py-1.5 text-[13px] leading-[18px]', child: 'min-h-7 gap-2 px-2 py-[5px] text-[12.5px] leading-[18px]', tile: 'size-8', rule: 'ml-[15px]' },
}
const sz = computed(() => SIZE[props.size] || SIZE.md)
const BASE = 'group/nav relative flex min-w-0 items-center rounded-lg text-left outline-none transition-colors duration-150 focus-visible:focus-ring motion-reduce:transition-none disabled:cursor-not-allowed disabled:opacity-45'
const ON = 'bg-brand-50 font-semibold text-brand-700'
const OFF = 'font-medium text-ink-2 hover:bg-surface-3 hover:text-ink disabled:hover:bg-transparent disabled:hover:text-ink-2'
const iconTone = (on) => (on ? 'text-brand-600' : 'text-ink-4 group-hover/nav:text-ink-2')
const PILL = 'num shrink-0 rounded-full px-[7px] py-px text-[11.5px] font-semibold leading-[16px]'
const BADGE = 'shrink-0 rounded-full px-1.5 text-[10.5px] font-semibold leading-[18px] ring-1 ring-inset'
</script>
<template>
  <nav ref="root" :aria-label="label" :data-collapsed="collapsed || undefined" class="min-w-0" @keydown="onKey" @focusin="onFocusIn">
    <ul role="list" :class="['flex min-w-0 flex-col gap-0.5', collapsed && 'items-center']">
      <template v-for="r in rows" :key="r.id">
        <li v-if="r.kind === 'divider'" role="separator" :class="['my-1.5 h-px shrink-0 bg-line', collapsed ? 'w-5' : 'self-stretch']" />
        <!-- A heading is a label, not an item: small capitals, no hover, no icon. Collapsed, it is a short rule. -->
        <li v-else-if="r.kind === 'heading'" :data-nav-heading="r.text" :class="collapsed ? 'my-1.5 h-px w-5 shrink-0 bg-line first:hidden' : ['pb-1 pt-4 text-[10.5px] font-bold uppercase leading-4 tracking-[0.08em] text-ink-3 first:pt-0.5', size === 'sm' ? 'px-2' : 'px-2.5']">
          <template v-if="!collapsed">{{ r.text }}</template><span v-else class="sr-only">{{ r.text }}</span>
        </li>
        <li v-else :class="['min-w-0', !collapsed && 'w-full']">
          <!-- icons only -->
          <Tooltip v-if="collapsed" :text="tipText(r.item)" placement="right" :delay="150">
            <component :is="tagOf(r.item)" v-bind="bind(r.item)" :data-nav-key="r.item.key" :tabindex="r.item.key === tabKey ? 0 : -1"
              :aria-label="tipText(r.item)" :aria-current="isCurrent(r.item) ? 'page' : undefined"
              :aria-haspopup="r.kids.length ? 'true' : undefined" :aria-expanded="r.kids.length ? fly?.key === r.item.key : undefined"
              :class="[BASE, 'justify-center', sz.tile, isCurrent(r.item) || holdsCurrent(r.item) ? ON : OFF]" @click="pick(r.item, $event)">
              <Icon v-if="r.item.icon" :name="r.item.icon" :class="['!size-[18px]', iconTone(isCurrent(r.item) || holdsCurrent(r.item))]" />
              <span v-else class="text-[13px] font-semibold" aria-hidden="true">{{ initial(r.item) }}</span>
              <i v-if="r.item.count != null || badgeOf(r.item)" data-nav-dot class="absolute right-1 top-1 size-2 rounded-full bg-brand-500 ring-2 ring-surface" />
            </component>
          </Tooltip>
          <template v-else>
            <component :is="tagOf(r.item)" v-bind="bind(r.item)" :data-nav-key="r.item.key" :tabindex="r.item.key === tabKey ? 0 : -1"
              :aria-current="isCurrent(r.item) ? 'page' : undefined" :aria-expanded="r.kids.length ? isOpen(r.item.key) : undefined" :aria-controls="r.kids.length ? `${uid}-${r.item.key}` : undefined"
              :class="[BASE, 'w-full', sz.item, isCurrent(r.item) ? ON : holdsCurrent(r.item) ? 'font-semibold text-ink hover:bg-surface-3' : OFF]" @click="pick(r.item, $event)">
              <Icon v-if="r.item.icon" :name="r.item.icon" :class="['!size-4', wrap && 'mt-0.5 self-start', iconTone(isCurrent(r.item) || holdsCurrent(r.item))]" />
              <span :class="['min-w-0 flex-1', wrap ? 'break-words' : 'truncate']">{{ r.item.label }}</span>
              <span v-if="badgeOf(r.item)" :class="[BADGE, tone(badgeOf(r.item).tone).badge]">{{ badgeOf(r.item).label }}</span>
              <span v-if="r.item.count != null" :class="[PILL, isCurrent(r.item) ? 'bg-brand-100 text-brand-700' : 'bg-surface-3 text-ink-3']">{{ countText(r.item.count) }}</span>
              <i v-if="r.kids.length && !isOpen(r.item.key) && holdsCurrent(r.item)" class="size-1.5 shrink-0 rounded-full bg-brand-500" aria-hidden="true" />
              <Icon v-if="r.kids.length" name="chevron-right" :class="['!size-3.5 text-ink-4 transition-transform duration-200 motion-reduce:transition-none', isOpen(r.item.key) && 'rotate-90']" />
            </component>
            <!-- 0fr to 1fr: the children ease open to their own height. Closed, they leave the Tab order (inert). -->
            <div v-if="r.kids.length" :class="['grid transition-[grid-template-rows] duration-200 ease-out motion-reduce:transition-none', isOpen(r.item.key) ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]']">
              <div :id="`${uid}-${r.item.key}`" class="min-h-0 overflow-hidden" :inert="isOpen(r.item.key) ? undefined : true">
                <ul role="list" :aria-label="r.item.label" :class="['mb-1 mt-0.5 flex flex-col gap-0.5 border-l border-line py-0.5 pl-2 pr-0.5', sz.rule]">
                  <li v-for="c in r.kids" :key="c.key" class="min-w-0">
                    <component :is="tagOf(c)" v-bind="bind(c)" :data-nav-key="c.key" :tabindex="c.key === tabKey ? 0 : -1" :aria-current="isCurrent(c) ? 'page' : undefined"
                      :class="[BASE, 'w-full', sz.child, isCurrent(c) ? ON : OFF, '!font-normal', isCurrent(c) && '!font-semibold']" @click="pick(c, $event)">
                      <Icon v-if="c.icon" :name="c.icon" :class="['!size-4', iconTone(isCurrent(c))]" />
                      <span :class="['min-w-0 flex-1', wrap ? 'break-words' : 'truncate']">{{ c.label }}</span>
                      <span v-if="badgeOf(c)" :class="[BADGE, tone(badgeOf(c).tone).badge]">{{ badgeOf(c).label }}</span>
                      <span v-if="c.count != null" :class="[PILL, isCurrent(c) ? 'bg-brand-100 text-brand-700' : 'bg-surface-3 text-ink-3']">{{ countText(c.count) }}</span>
                    </component>
                  </li>
                </ul>
              </div>
            </div>
          </template>
        </li>
      </template>
    </ul>
    <Teleport to="body">
      <div v-if="fly" ref="flyEl" data-nav-flyout :style="fly.style" class="fixed z-[80] w-max min-w-[180px] max-w-[min(260px,calc(100vw/var(--z)-16px))] rounded-xl border border-line bg-surface p-1.5 text-ink-2 shadow-lg" @keydown="onFlyKey">
        <div class="px-2.5 pb-1 pt-1.5 text-[10.5px] font-bold uppercase leading-4 tracking-[0.08em] text-ink-3">{{ fly.label }}</div>
        <ul role="list" :aria-label="fly.label" class="flex flex-col gap-0.5">
          <li v-for="c in fly.kids" :key="c.key">
            <component :is="tagOf(c)" v-bind="bind(c)" :data-nav-key="c.key" :aria-current="isCurrent(c) ? 'page' : undefined" :class="[BASE, 'w-full', SIZE.md.child, isCurrent(c) ? ON : OFF]" @click="pick(c, $event)">
              <Icon v-if="c.icon" :name="c.icon" :class="['!size-4', iconTone(isCurrent(c))]" />
              <span class="min-w-0 flex-1 truncate">{{ c.label }}</span>
              <span v-if="badgeOf(c)" :class="[BADGE, tone(badgeOf(c).tone).badge]">{{ badgeOf(c).label }}</span>
              <span v-if="c.count != null" :class="[PILL, isCurrent(c) ? 'bg-brand-100 text-brand-700' : 'bg-surface-3 text-ink-3']">{{ countText(c.count) }}</span>
            </component>
          </li>
        </ul>
      </div>
    </Teleport>
  </nav>
</template>
