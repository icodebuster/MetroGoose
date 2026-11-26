<script setup>
/**
 * A small count or dot pinned to the corner of whatever is in its slot: unread count on a bell, a dot on a tab or nav icon, presence on an avatar.
 * <Indicator :count="3" label="3 unread notifications"><Btn icon="bell" title="Notifications" /></Indicator>
 * <Indicator dot tone="blue" label="New activity"><Icon name="inbox" /></Indicator>
 * <Indicator status="online" shape="circle" position="bottom-right"><Avatar name="Sam Rivera" /></Indicator>
 * count: the number. 0 (or no count and no dot) shows nothing, unless show-zero. max: above it the count reads "99+" (default 99).
 * dot: a plain dot instead of a number. With a count as well, the dot shows while the count is above 0.
 * status: presence, drawn as a dot: online (green) | away (amber) | busy (red, with a bar) | offline (hollow grey). It sets the label too.
 * tone: red (default for counts) | brand | gray | green | amber | blue | violet | orange. size: sm | md (default) | lg.
 * position: top-right (default) | top-left | bottom-right | bottom-left. shape: rect (default) | circle. circle moves the mark in onto
 *   the edge of a round thing such as an avatar. inset: any CSS length, to pull the mark further in (an icon inside a padded button).
 * pulse: a ring that pings outward, for something happening right now. It is off when the user prefers reduced motion.
 * label: the text screen readers get, for example "3 unread notifications". Without it they hear the count, or the status. A plain dot
 *   has no meaning without a label, so always give one. A change is announced politely (it waits for the reader to finish).
 * ring: the outline that separates the mark from what it sits on. It is the surface colour by default. On another background pass that
 *   colour (ring="var(--color-canvas)"), or set --indicator-ring on any parent and every indicator inside follows. ring="none" removes it.
 * The count pops briefly when it changes (not with reduced motion). The mark lets clicks through to the thing under it.
 */
import { computed, ref, watch } from 'vue'
const props = defineProps({
  count: { type: Number, default: undefined },
  max: { type: Number, default: 99 },
  dot: Boolean,
  status: String,
  tone: String,
  position: { type: String, default: 'top-right' },
  shape: { type: String, default: 'rect' },
  inset: String,
  size: { type: String, default: 'md' },
  pulse: Boolean,
  showZero: Boolean,
  label: String,
  ring: { type: String, default: undefined },
})

const STATUS = { online: { tone: 'green', label: 'Online' }, away: { tone: 'amber', label: 'Away' }, busy: { tone: 'red', label: 'Busy' }, offline: { tone: 'gray', label: 'Offline' } }
const st = computed(() => STATUS[props.status])
const hasCount = computed(() => typeof props.count === 'number' && !Number.isNaN(props.count))
const isDot = computed(() => props.dot || !!st.value)
const visible = computed(() => {
  if (st.value) return true
  if (hasCount.value) return props.count > 0 || props.showZero
  return props.dot
})
const shown = computed(() => (hasCount.value ? (props.count > props.max ? `${props.max}+` : String(Math.max(0, props.count))) : ''))
const said = computed(() => (!visible.value ? '' : props.label || (st.value ? st.value.label : isDot.value ? '' : shown.value)))

// Solid fills with text that passes on them. A dot only needs the fill.
const FILL = {
  red: 'bg-red-600 text-white', brand: 'bg-brand-500 text-on-brand', teal: 'bg-brand-500 text-on-brand', gray: 'bg-gray-500 text-white',
  green: 'bg-emerald-600 text-white', amber: 'bg-amber-400 text-amber-950', blue: 'bg-blue-600 text-white', violet: 'bg-violet-600 text-white', orange: 'bg-orange-600 text-white',
}
const fill = computed(() => FILL[props.tone || st.value?.tone] || FILL.red)
const COUNT = { sm: 'h-4 min-w-4 px-1 text-[10px]', md: 'h-[18px] min-w-[18px] px-[5px] text-[10.5px]', lg: 'h-5 min-w-5 px-1.5 text-[11.5px]' }
const DOT = { sm: 'size-2', md: 'size-2.5', lg: 'size-3' }

// The mark's centre sits on the corner of the slot's box. A circle's edge is 14.6% in from each side of its box.
const place = computed(() => {
  const [v, hz] = (props.position || 'top-right').split('-')
  const d = props.inset || (props.shape === 'circle' ? '14.6%' : '0px')
  return { [v === 'bottom' ? 'bottom' : 'top']: d, [hz === 'left' ? 'left' : 'right']: d, translate: `${hz === 'left' ? '-50%' : '50%'} ${v === 'bottom' ? '50%' : '-50%'}` }
})
const ringStyle = computed(() => (props.ring === 'none' ? { boxShadow: 'none' } : props.ring ? { '--indicator-ring': props.ring } : null))

// A short pop when the number changes, so the eye catches it. Web Animations, so nothing is added to the stylesheet.
const mark = ref(null)
watch(shown, (now, was) => {
  if (!now || !was || isDot.value || !mark.value?.animate) return
  if (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches) return
  mark.value.animate([{ scale: 1 }, { scale: 1.28 }, { scale: 1 }], { duration: 260, easing: 'ease-out' })
}, { flush: 'post' })
</script>
<template>
  <span class="relative inline-flex max-w-full shrink-0 align-middle" data-indicator>
    <slot />
    <Transition enter-from-class="scale-0 opacity-0" enter-active-class="transition-[scale,opacity] duration-150 ease-out motion-reduce:transition-none"
      leave-to-class="scale-0 opacity-0" leave-active-class="transition-[scale,opacity] duration-100 ease-in motion-reduce:transition-none">
      <span v-if="visible" aria-hidden="true" data-indicator-mark :data-status="status" class="pointer-events-none absolute z-[1] inline-flex" :style="place">
        <i v-if="pulse" :class="['absolute inset-0 animate-ping rounded-full opacity-70 motion-reduce:hidden', fill]" />
        <span ref="mark" :style="ringStyle"
          :class="['num relative inline-flex items-center justify-center rounded-full font-bold not-italic leading-none shadow-[0_0_0_2px_var(--indicator-ring,var(--color-surface))]',
            isDot ? DOT[size] || DOT.md : COUNT[size] || COUNT.md,
            status === 'offline' ? 'border-2 border-gray-400 bg-surface' : fill]">
          <template v-if="!isDot">{{ shown }}</template>
          <i v-else-if="status === 'busy' && size !== 'sm'" class="block h-[2px] w-1/2 rounded-full bg-white" />
        </span>
      </span>
    </Transition>
    <!-- Always in the page, so a change of text is announced; the visible mark is decoration for screen readers. -->
    <span class="sr-only" role="status" data-indicator-label>{{ said }}</span>
  </span>
</template>
