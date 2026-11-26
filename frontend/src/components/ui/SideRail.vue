<script setup>
/**
 * A strip of tools down the edge of a page: an icon and a short label each. Pressing one opens its panel beside the rail.
 * <SideRail v-model="tool" :items="[{ key: 'details', label: 'Details', icon: 'settings' }, { key: 'review', label: 'Review', icon: 'list-checks', badge: '0/12' }]" />
 * v-model: the key of the open tool, or null. Pressing the open tool again closes it.
 * items: [{ key, label, icon, badge?, badgeTone?, alert?, title?, disabled?, to? }], and '-' for a divider.
 *   badge: a count or short text at the corner of the icon (3, "0/12"). badge-tone: gray (default) | teal | blue | amber | red | green | violet.
 *   alert: a red mark for something that needs attention. Say what in `title` ("2 exclusions to review"), so it is not colour alone.
 *   to: the tool is a link to a page of its own, not a panel switch.
 * compact: icons only, with each label as a tooltip; a badge longer than two characters becomes a dot. side: right (default) | left, for the border.
 * label: the accessible name of the rail. controls: id prefix of the panels, set by RailLayout so each button points at its panel.
 * Keys: Up and Down move between tools, Home and End jump to the ends, Enter or Space opens.
 * Emits select (the item) on every press. To get the rail, the panels and the page content laid out together, use RailLayout.
 */
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  items: { type: Array, required: true },
  compact: Boolean,
  side: { type: String, default: 'right' },
  label: { type: String, default: 'Tools' },
  controls: String,
})
const model = defineModel({ type: [String, Number], default: null })
const emit = defineEmits(['select'])
const root = ref(null)
const tools = computed(() => props.items.filter((it) => it !== '-' && it && !it.disabled))
// One tab stop for the whole rail: the open tool, or the first one.
const stop = computed(() => (tools.value.some((t) => t.key === model.value) ? model.value : tools.value[0]?.key))

function press(it) {
  if (it.disabled) return
  emit('select', it)
  if (!it.to) model.value = model.value === it.key ? null : it.key
}
function onKey(e) {
  const btns = [...(root.value?.querySelectorAll('[data-rail-key]:not([aria-disabled="true"])') || [])]
  const i = btns.indexOf(document.activeElement)
  const go = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: btns.length - 1 }[e.key]
  if (go == null || i < 0) return
  e.preventDefault()
  btns[(go + btns.length) % btns.length]?.focus()
}
const BADGE = {
  gray: 'bg-surface-3 text-ink-2', teal: 'bg-brand-500 text-on-brand', blue: 'bg-blue-500 text-white', amber: 'bg-amber-500 text-white',
  red: 'bg-red-500 text-white', green: 'bg-emerald-500 text-white', violet: 'bg-violet-500 text-white',
}
const name = (it) => it.title || (it.alert ? `${it.label}, needs attention` : it.badge != null ? `${it.label}, ${it.badge}` : it.label)
</script>
<template>
  <nav ref="root" role="toolbar" aria-orientation="vertical" :aria-label="label" @keydown="onKey"
    :class="['flex shrink-0 flex-col gap-1 overflow-y-auto bg-surface p-1.5 scrollbar-thin', compact ? 'w-[52px]' : 'w-[76px]', side === 'left' ? 'border-r border-line' : 'border-l border-line']">
    <template v-for="(it, i) in items" :key="it === '-' ? `d${i}` : it.key">
      <hr v-if="it === '-'" class="mx-2 my-1 border-line" />
      <component :is="it.to ? 'RouterLink' : 'button'" v-else :to="it.to" :type="it.to ? undefined : 'button'" :data-rail-key="it.key" :title="compact || it.title ? name(it) : undefined" :aria-label="name(it)"
        :aria-expanded="it.to ? undefined : model === it.key" :aria-controls="!it.to && controls ? `${controls}-${it.key}` : undefined" :aria-disabled="it.disabled || undefined"
        :tabindex="it.disabled ? -1 : it.key === stop ? 0 : -1" @click="press(it)"
        :class="['flex w-full flex-col items-center rounded-lg text-center text-[11px] font-medium leading-[14px] outline-none transition-colors focus-visible:focus-ring', compact ? 'py-2.5' : 'gap-1 px-0.5 py-2',
          it.disabled ? 'cursor-not-allowed text-ink-4 opacity-60' : model === it.key ? 'bg-brand-50 text-brand-700' : 'text-ink-3 hover:bg-surface-3 hover:text-ink']">
        <span class="relative grid place-items-center [&_svg]:size-[19px]">
          <Icon :name="it.icon || 'circle'" />
          <span v-if="it.alert" aria-hidden="true" class="absolute -right-2 -top-1.5 grid size-3.5 place-items-center rounded-full bg-red-500 text-[10px] font-bold leading-none text-white ring-2 ring-surface">!</span>
          <!-- An icon-only rail has no room for "4/12": a longer badge shrinks to a dot there, and the tooltip still says it. -->
          <span v-else-if="it.badge != null && it.badge !== '' && compact && String(it.badge).length > 2" aria-hidden="true" :class="['absolute -right-1.5 -top-1 size-2.5 rounded-full ring-2 ring-surface', BADGE[it.badgeTone] || 'bg-ink-3']" />
          <span v-else-if="it.badge != null && it.badge !== ''" aria-hidden="true"
            :class="['num absolute -top-2 left-[calc(100%-7px)] whitespace-nowrap rounded-full px-1 text-[10px] font-semibold leading-[15px] ring-2 ring-surface', BADGE[it.badgeTone] || BADGE.gray]">{{ it.badge }}</span>
        </span>
        <span v-if="!compact" class="max-w-full truncate">{{ it.label }}</span>
      </component>
    </template>
  </nav>
</template>
