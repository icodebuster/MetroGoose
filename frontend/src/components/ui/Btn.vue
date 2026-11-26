<script setup>
/**
 * Button / link button.
 * <Btn variant="primary" icon="plus" to="/leads/new">New lead</Btn>
 * <Btn icon="more" title="More actions" />   (icon-only)
 * variant: secondary (default) | primary | ghost | danger | danger-solid | soft
 * size: md (default) | sm | lg
 * `loading` swaps the icon for a spinner and disables the button (use for "running" states).
 * kbd: the button's keyboard shortcut, shown as a small key at its end. Written as useHotkeys writes it ('n', 'mod+s', 'shift+enter'),
 *   it prints the way the platform does: the Command sign on a Mac, Ctrl elsewhere. On an icon-only button it joins the tooltip instead.
 * hotkey: also bind that shortcut, so pressing it clicks the button. A single key stays quiet while someone types in a field; one with
 *   Ctrl, Cmd or Alt works there too. Nothing happens while the button is disabled, loading, hidden or behind an open dialog.
 *   Without it the key is only a hint, for a shortcut the page binds itself (useHotkeys).
 */
import { computed, onBeforeUnmount, ref, useSlots, watch } from 'vue'
import Icon from './Icon.vue'
import { comboAria, comboHasModifier, comboLabel, useHotkeys } from './useHotkeys'
const props = defineProps({
  variant: { type: String, default: 'secondary' },
  size: { type: String, default: 'md' },
  icon: String,
  iconRight: String,
  to: String,
  href: String,
  title: String,
  kbd: String,
  hotkey: Boolean,
  disabled: Boolean,
  block: Boolean,
  loading: Boolean,
})
const slots = useSlots()
const iconOnly = computed(() => !slots.default && props.icon)
const key = computed(() => (props.kbd ? comboLabel(props.kbd) : ''))
// An icon-only button has no room for the key, so it joins the tooltip. The accessible name stays the plain title.
const tip = computed(() => (props.title && key.value && iconOnly.value ? `${props.title} (${key.value})` : props.title))
const keys = computed(() => (props.hotkey && props.kbd ? comboAria(props.kbd) : undefined))

/* ---- hotkey: the shortcut clicks the button ---- */
const root = ref(null)
const flash = ref(false) // a short ring, so a key press is seen to land on the button
let stop = null, flashTimer = 0
function press(e) {
  const el = root.value?.$el || root.value
  if (!el?.click || props.disabled || props.loading) return
  if (!el.getClientRects().length || el.closest('[inert]')) return // not on screen, or under a layer that has taken the page away
  const dialog = [...document.querySelectorAll('[aria-modal="true"], [role="dialog"], [data-overlay]')].pop()
  if (dialog && !dialog.contains(el)) return
  e.preventDefault()
  flash.value = true
  clearTimeout(flashTimer)
  flashTimer = setTimeout(() => { flash.value = false }, 180)
  el.click()
}
watch(() => (props.hotkey && props.kbd) || '', (combo) => {
  stop?.()
  stop = combo ? useHotkeys({ [combo]: { handler: press, input: comboHasModifier(combo), preventDefault: false } }).stop : null
}, { immediate: true })
onBeforeUnmount(() => { stop?.(); clearTimeout(flashTimer) })
const VARIANT = {
  secondary: 'bg-surface text-ink-2 border-line-strong shadow-xs hover:bg-surface-2 hover:text-ink dark:hover:bg-surface-3',
  primary: 'bg-brand-500 text-on-brand border-brand-500 shadow-xs hover:bg-brand-600 hover:border-brand-600',
  ghost: 'bg-transparent text-ink-3 border-transparent hover:bg-surface-3 hover:text-ink',
  danger: 'bg-surface text-red-700 border-red-200 shadow-xs hover:bg-red-50 dark:text-red-300 dark:border-red-500/40 dark:hover:bg-red-500/10',
  'danger-solid': 'bg-red-600 text-white border-red-600 shadow-xs hover:bg-red-700',
  soft: 'bg-brand-50 text-brand-700 border-brand-100 hover:bg-brand-100',
}
const SIZE = { sm: 'h-[30px] px-2.5 text-[12.5px] gap-1.5 rounded-[7px] [&_svg]:size-3.5', md: 'h-9 px-3.5 text-[13.5px] gap-2 rounded-lg [&_svg]:size-4', lg: 'h-[42px] px-[18px] text-[14.5px] gap-2 rounded-lg [&_svg]:size-4' }
const ICON_SIZE = { sm: 'w-[30px] !px-0', md: 'w-9 !px-0', lg: 'w-[42px] !px-0' }
const cls = computed(() => [
  'inline-flex items-center justify-center border font-semibold whitespace-nowrap transition-colors focus-visible:focus-ring',
  VARIANT[props.variant] || VARIANT.secondary,
  SIZE[props.size] || SIZE.md,
  iconOnly.value && ICON_SIZE[props.size],
  props.block && 'w-full',
  (props.disabled || props.loading) && 'opacity-60 pointer-events-none',
  flash.value && 'ring-[3px] ring-brand-500/30',
])
// The key sits on the button's own colour: a tinted chip on filled buttons, an outlined one on the rest.
const CHIP = { primary: 'border-on-brand/30 bg-on-brand/15 text-on-brand', 'danger-solid': 'border-white/30 bg-white/15 text-white' }
const chip = computed(() => ['rounded border px-1.5 py-0.5 text-[11px] font-medium leading-none', CHIP[props.variant] || 'border-line bg-surface text-ink-3'])
</script>
<template>
  <RouterLink v-if="to" ref="root" :to="to" :class="cls" :title="tip" :aria-label="title" :aria-keyshortcuts="keys">
    <Icon v-if="icon" :name="icon" /><slot /><Icon v-if="iconRight" :name="iconRight" />
    <span v-if="key && !iconOnly" data-kbd :class="chip">{{ key }}</span>
  </RouterLink>
  <a v-else-if="href" ref="root" :href="href" :class="cls" :title="tip" :aria-label="title" :aria-keyshortcuts="keys">
    <Icon v-if="icon" :name="icon" /><slot /><Icon v-if="iconRight" :name="iconRight" />
    <span v-if="key && !iconOnly" data-kbd :class="chip">{{ key }}</span>
  </a>
  <button v-else ref="root" type="button" :class="cls" :title="tip" :aria-label="title" :aria-keyshortcuts="keys" :disabled="disabled || loading">
    <svg v-if="loading" class="animate-spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M12 3a9 9 0 1 0 9 9" /></svg>
    <Icon v-else-if="icon" :name="icon" /><slot /><Icon v-if="iconRight" :name="iconRight" />
    <span v-if="key && !iconOnly" data-kbd :class="chip">{{ key }}</span>
  </button>
</template>
