<script setup>
/**
 * The app's navigation, in two forms:
 *   <AppSidebar :active="route.meta.nav" />          fixed on the left from 768px up. Width comes from --sb-w (set by AppShell);
 *                                                     it collapses to icons, and its right edge drags to resize (double-click resets).
 *   <AppSidebar mobile :active="..." @close="..." /> the same list as a drawer panel for small screens (AppShell draws the backdrop).
 * Items and groups come from lib/nav.js. Groups fold; what is folded is remembered in this browser.
 */
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { NAV } from '@/lib/nav'
import { ui, SIDEBAR } from '@/lib/state'
import { currentZoom } from '@/lib/display'
import { useReviewCount } from '@/stores/review'

const props = defineProps({ active: String, mobile: Boolean })
const emit = defineEmits(['close'])

/** Live badge counts, by the `badge` name on a nav item. */
const { count: reviewCount } = useReviewCount()
const COUNTS = { review: () => reviewCount.value }
const countOf = (it) => (it.badge && COUNTS[it.badge] ? COUNTS[it.badge]() : 0)
const countText = (n) => (n > 99 ? '99+' : String(n))

const collapsed = computed(() => !props.mobile && ui.collapsed)

/* ---- resize by dragging the right edge (desktop) ---- */
let raf = 0
function onMove(e) {
  cancelAnimationFrame(raf)
  raf = requestAnimationFrame(() => {
    const x = e.clientX / currentZoom()
    if (x < SIDEBAR.snap) { ui.collapsed = true; return }
    ui.collapsed = false
    ui.sidebarW = Math.round(Math.min(SIDEBAR.max, Math.max(SIDEBAR.min, x)))
  })
}
function stop() {
  ui.resizing = false
  document.body.style.cursor = ''
  document.body.style.userSelect = ''
  window.removeEventListener('pointermove', onMove)
  window.removeEventListener('pointerup', stop)
}
function start(e) {
  e.preventDefault()
  ui.resizing = true
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', stop)
}
function reset() { ui.collapsed = false; ui.sidebarW = SIDEBAR.default }
onBeforeUnmount(stop)

/* ---- folding groups. In icon-only mode every group is shown. ---- */
const isOpen = (g) => collapsed.value || !g.heading || !ui.closedGroups.includes(g.key)
const hasActive = (g) => g.items.some((i) => i.key === props.active)
function toggleGroup(key) {
  const i = ui.closedGroups.indexOf(key)
  i < 0 ? ui.closedGroups.push(key) : ui.closedGroups.splice(i, 1)
}

const fade = 'whitespace-nowrap transition-opacity duration-200 motion-reduce:transition-none'

/* ---- icon-only mode: a label appears beside the icon you hover or focus ---- */
const tip = ref(null) // { label, group, count, top }
function showTip(e, label, group = '', count = 0) {
  if (!collapsed.value) return
  const r = e.currentTarget.getBoundingClientRect()
  tip.value = { label, group, count, top: (r.top + r.height / 2) / currentZoom() }
}
const hideTip = () => (tip.value = null)
watch(collapsed, hideTip)
</script>
<template>
  <aside aria-label="Main navigation"
    :class="['flex flex-col overflow-hidden bg-nav text-nav-text',
      mobile ? 'h-full w-[min(300px,86vw)] shadow-xl' : ['fixed bottom-0 left-0 top-0 z-20 w-[var(--sb-w)] border-r border-black/20 max-md:hidden', !ui.resizing && 'transition-[width] duration-300 ease-[cubic-bezier(.2,.8,.2,1)] motion-reduce:transition-none']]">
    <div class="flex h-[60px] shrink-0 items-center gap-2.5 px-[22px]">
      <RouterLink to="/" class="flex min-w-0 items-center gap-2.5 rounded-lg outline-none focus-visible:focus-ring" aria-label="MetroGoose, overview">
        <span class="grid size-7 shrink-0 place-items-center rounded-lg bg-gradient-to-br from-brand-400 to-brand-600 text-on-brand [&_svg]:size-4"><Icon name="route" /></span>
        <span :class="[fade, 'text-base font-semibold tracking-[-0.01em] text-nav-strong', collapsed && 'opacity-0']">MetroGoose</span>
      </RouterLink>
      <button v-if="mobile" type="button" aria-label="Close menu" class="ml-auto grid size-8 place-items-center rounded-lg text-nav-text outline-none hover:bg-white/10 hover:text-nav-strong focus-visible:focus-ring [&_svg]:size-[18px]" @click="emit('close')"><Icon name="x" /></button>
    </div>

    <nav class="scrollbar-thin flex-1 overflow-y-auto overflow-x-hidden px-3 pb-4 pt-2 [scrollbar-color:var(--color-nav-muted)_transparent]" aria-label="Sections">
      <div v-for="(g, gi) in NAV" :key="g.key" :class="gi ? 'mt-3' : 'mt-1'">
        <button v-if="g.heading" type="button" :disabled="collapsed" :aria-expanded="isOpen(g)" @click="toggleGroup(g.key)"
          class="group/h relative flex h-[26px] w-full items-center rounded-md px-2.5 text-left outline-none hover:bg-white/[.04] focus-visible:focus-ring disabled:hover:bg-transparent">
          <span :class="[fade, 'flex-1 text-[11px] font-semibold uppercase tracking-[0.07em]', hasActive(g) ? 'text-nav-text' : 'text-nav-muted', collapsed && 'opacity-0']">{{ g.heading }}</span>
          <span v-if="!isOpen(g) && hasActive(g) && !collapsed" class="mr-1.5 size-1.5 rounded-full bg-brand-300" title="The current page is in this group" />
          <Icon name="chevron-down" :class="['!size-3.5 text-nav-muted transition-all duration-200 group-hover/h:text-nav-text motion-reduce:transition-none', !isOpen(g) && '-rotate-90', collapsed && 'opacity-0']" />
          <span :class="['absolute left-[14px] right-[14px] top-[12px] h-px bg-white/10 transition-opacity duration-200', collapsed ? 'opacity-100' : 'opacity-0']" />
        </button>
        <div :class="['grid transition-[grid-template-rows,opacity] duration-300 ease-[cubic-bezier(.2,.8,.2,1)] motion-reduce:transition-none', isOpen(g) ? 'grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0']">
          <div class="min-h-0 overflow-hidden">
            <div class="pt-0.5">
              <RouterLink v-for="it in g.items" :key="it.key" :to="it.to" :tabindex="isOpen(g) ? undefined : -1" :aria-current="active === it.key ? 'page' : undefined"
                @mouseenter="showTip($event, it.label, g.heading, countOf(it))" @mouseleave="hideTip" @focus="showTip($event, it.label, g.heading, countOf(it))" @blur="hideTip"
                :class="['relative flex h-[34px] items-center gap-3 rounded-lg px-[13px] text-sm font-medium outline-none transition-colors focus-visible:focus-ring [&_svg]:size-[18px] [&_svg]:shrink-0',
                  active === it.key ? 'bg-brand-500/15 text-white before:absolute before:bottom-2 before:left-0 before:top-2 before:w-[3px] before:rounded-r before:bg-brand-300 [&_svg]:text-brand-300' : 'hover:bg-white/5 hover:text-nav-strong [&_svg]:opacity-85']">
                <Icon :name="it.icon" />
                <span :class="[fade, 'min-w-0 flex-1 truncate', collapsed && 'opacity-0']" :title="collapsed ? undefined : it.label">{{ it.label }}</span>
                <span v-if="countOf(it)" :aria-label="`${countOf(it)} waiting`"
                  :class="['rounded-full px-2 py-px text-[11.5px] font-semibold transition-all duration-200 motion-reduce:transition-none', it.hot ? 'bg-red-500 text-white' : 'bg-white/[.07] text-nav-text',
                    collapsed && 'absolute left-[30px] top-[3px] !px-1 !py-0 text-[9.5px] leading-[14px] ring-2 ring-nav']">{{ countText(countOf(it)) }}</span>
              </RouterLink>
            </div>
          </div>
        </div>
      </div>
    </nav>

    <div v-if="!mobile" class="shrink-0 border-t border-white/[.06] p-3">
      <button type="button" :aria-pressed="ui.collapsed" :title="ui.collapsed ? undefined : 'Collapse sidebar'" @click="ui.collapsed = !ui.collapsed"
        @mouseenter="showTip($event, 'Expand sidebar')" @mouseleave="hideTip" @focus="showTip($event, 'Expand sidebar')" @blur="hideTip"
        class="flex h-[34px] w-full items-center gap-3 rounded-lg px-[13px] text-sm font-medium outline-none hover:bg-white/5 hover:text-nav-strong focus-visible:focus-ring [&_svg]:size-[18px] [&_svg]:shrink-0">
        <Icon name="sidebar" :class="['transition-transform duration-300 motion-reduce:transition-none', ui.collapsed && 'rotate-180']" />
        <span :class="[fade, ui.collapsed && 'opacity-0']">Collapse</span>
      </button>
    </div>

    <!-- label beside the icon in icon-only mode -->
    <Teleport v-if="!mobile" to="body">
      <Transition enter-from-class="opacity-0 -translate-x-1" enter-active-class="transition duration-100 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-75">
        <div v-if="tip && collapsed" :style="{ top: tip.top + 'px', left: SIDEBAR.collapsed + 10 + 'px' }" role="tooltip"
          class="pointer-events-none fixed z-[90] flex -translate-y-1/2 items-center gap-2 rounded-lg bg-nav-2 py-1.5 pl-3 pr-2.5 text-[13px] font-semibold text-white shadow-lg ring-1 ring-white/10">
          <span v-if="tip.group" class="text-[11px] font-medium uppercase tracking-[0.06em] text-nav-text">{{ tip.group }}</span>
          <span v-if="tip.group" class="h-3 w-px bg-white/15" />
          {{ tip.label }}
          <span v-if="tip.count" class="rounded-full bg-red-500 px-1.5 text-[11px] text-white">{{ countText(tip.count) }}</span>
        </div>
      </Transition>
    </Teleport>

    <!-- resize handle -->
    <div v-if="!mobile" role="separator" aria-orientation="vertical" title="Drag to resize, double-click to reset"
      class="group absolute inset-y-0 right-0 z-10 w-1.5 cursor-col-resize" @pointerdown="start" @dblclick="reset">
      <span :class="['absolute inset-y-0 right-0 w-0.5 transition-colors', ui.resizing ? 'bg-brand-400' : 'bg-transparent group-hover:bg-brand-400/70']" />
    </div>
  </aside>
</template>
