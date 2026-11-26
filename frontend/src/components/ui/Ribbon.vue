<script setup>
/**
 * A label pinned to the corner or edge of a card or an image: "Preferred", "Sold out", "Draft", "New price".
 * <Ribbon text="Preferred" tone="brand"><Card title="Example Print" /></Ribbon>
 * It wraps whatever is in the default slot and draws the ribbon over it. The slot content is not clipped or changed.
 * variant: corner (default, a diagonal band across a top corner) | flag (a tab hanging over the top edge, its ends folded behind the card)
 *   | edge (a flat label on the left or right edge with a small fold under it) | bookmark (a narrow tab with a notched tail: icon only,
 *   the text becomes its tooltip and its screen reader name).
 * text: the words on the ribbon. Keep it to one or two words. Text that does not fit is cut with an ellipsis, never wrapped or spilled.
 * tone: brand (default) | gray | green | amber | red | blue | violet | orange (teal is the brand). The fill is solid, so it reads in light and dark.
 * icon: an icon name before the text. A bookmark shows the icon alone (default: bookmark).
 * side: right (default) | left. Put it on the side away from the card's header actions. size: sm | md (default) | lg.
 * radius: corner only. The corner radius of the thing it sits on, so the band is clipped to the same curve (default 12px, a card).
 * show: false hides the ribbon and leaves the content as it is, so a record can gain or lose its ribbon without re-rendering.
 * inline: the wrapper shrinks to its content (an image or a tile) instead of filling the row.
 * The corner band lets clicks through to the card under it. flag, edge and bookmark stick out a few pixels past the card, so do not
 * put them inside a parent that clips (overflow hidden).
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  text: { type: String, required: true },
  variant: { type: String, default: 'corner' },
  tone: { type: String, default: 'brand' },
  icon: String,
  side: { type: String, default: 'right' },
  size: { type: String, default: 'md' },
  radius: { type: String, default: '12px' },
  show: { type: Boolean, default: true },
  inline: Boolean,
})

// Solid fills: a ribbon sits on photos and tinted covers, where the soft badge tints would wash out. Each pair passes for small bold text.
const FILL = {
  brand: 'bg-brand-500 text-on-brand',
  teal: 'bg-brand-500 text-on-brand',
  gray: 'bg-gray-600 text-white',
  green: 'bg-emerald-700 text-white',
  amber: 'bg-amber-400 text-amber-950',
  red: 'bg-red-600 text-white',
  blue: 'bg-blue-600 text-white',
  violet: 'bg-violet-600 text-white',
  orange: 'bg-orange-700 text-white',
}
const fill = computed(() => FILL[props.tone] || FILL.brand)
const right = computed(() => props.side !== 'left')

// corner: k is how far the band's centre line sits from the corner, t its thickness. The clip box is just big enough to hold it.
const CORNER = { sm: { k: 27, t: 18 }, md: { k: 34, t: 22 }, lg: { k: 42, t: 26 } }
const c = computed(() => CORNER[props.size] || CORNER.md)
const boxStyle = computed(() => {
  const s = Math.ceil(2 * c.value.k + c.value.t * 0.71) + 'px'
  return { width: s, height: s, [right.value ? 'borderTopRightRadius' : 'borderTopLeftRadius']: props.radius }
})
const bandStyle = computed(() => ({
  top: c.value.k + 'px', [right.value ? 'right' : 'left']: c.value.k + 'px', height: c.value.t + 'px', width: '200%',
  transform: `translate(${right.value ? '50%' : '-50%'}, -50%) rotate(${right.value ? 45 : -45}deg)`,
}))
// The band's short edge (the one nearer the corner) is what the text has to fit on.
const cornerMax = computed(() => Math.floor(2 * c.value.k * 1.414 - c.value.t - 8) + 'px')

const TEXT = { sm: 'text-[10.5px] leading-none', md: 'text-[11.5px] leading-none', lg: 'text-[12.5px] leading-none' }
const textCls = computed(() => TEXT[props.size] || TEXT.md)
const H = { sm: 'h-5', md: 'h-6', lg: 'h-7' }
const h = computed(() => H[props.size] || H.md)
const BOOK = { sm: 'h-7 w-[22px] [&_svg]:size-3', md: 'h-[34px] w-[26px] [&_svg]:size-3.5', lg: 'h-10 w-[30px] [&_svg]:size-4' }
</script>
<template>
  <div :class="['relative min-w-0', inline ? 'inline-block max-w-full align-top' : 'block']">
    <template v-if="show">
      <!-- corner: a clip box the size of the band, rounded like the card, so the band ends exactly on the card's curve -->
      <span v-if="variant === 'corner'" data-ribbon="corner" :class="['pointer-events-none absolute top-0 z-[2] overflow-hidden', right ? 'right-0' : 'left-0']" :style="boxStyle">
        <span :class="['absolute flex items-center justify-center font-semibold shadow-sm', fill, textCls]" :style="bandStyle">
          <span class="flex min-w-0 items-center gap-1" :style="{ maxWidth: cornerMax }">
            <Icon v-if="icon" :name="icon" class="!size-3" /><span data-ribbon-text class="truncate py-0.5">{{ text }}</span>
          </span>
        </span>
      </span>

      <!-- flag: hangs 6px over the top edge; the two dark triangles are the ends folding back behind the card -->
      <span v-else-if="variant === 'flag'" data-ribbon="flag" :title="text"
        :class="['absolute -top-1.5 z-[2] flex max-w-[min(calc(100%-44px),220px)] items-center gap-1 rounded-b-md pb-px font-semibold shadow-sm', fill, textCls, h, size === 'sm' ? 'px-2' : 'px-2.5', right ? 'right-4' : 'left-4']">
        <i aria-hidden="true" :class="['absolute right-full top-0 size-1.5 brightness-[.6] [clip-path:polygon(100%_0,100%_100%,0_100%)]', fill]" />
        <i aria-hidden="true" :class="['absolute left-full top-0 size-1.5 brightness-[.6] [clip-path:polygon(0_0,0_100%,100%_100%)]', fill]" />
        <Icon v-if="icon" :name="icon" class="!size-3.5" /><span data-ribbon-text class="truncate py-0.5">{{ text }}</span>
      </span>

      <!-- edge: sticks 6px out past the side; the triangle under it folds back to the card's edge -->
      <span v-else-if="variant === 'edge'" data-ribbon="edge" :title="text"
        :class="['absolute top-3 z-[2] flex max-w-[min(calc(100%-32px),220px)] items-center gap-1 font-semibold shadow-sm', fill, textCls, h, size === 'sm' ? 'px-2' : 'px-2.5',
          right ? '-right-1.5 rounded-l-md rounded-tr-[3px]' : '-left-1.5 rounded-r-md rounded-tl-[3px]']">
        <i aria-hidden="true" :class="['absolute top-full size-1.5 brightness-[.6]', fill, right ? 'right-0 [clip-path:polygon(0_0,100%_0,0_100%)]' : 'left-0 [clip-path:polygon(0_0,100%_0,100%_100%)]']" />
        <Icon v-if="icon" :name="icon" class="!size-3.5" /><span data-ribbon-text class="truncate py-0.5">{{ text }}</span>
      </span>

      <!-- bookmark: icon only. The words are still there for screen readers and as the tooltip. -->
      <span v-else data-ribbon="bookmark" :title="text" :class="['absolute -top-px z-[2] drop-shadow-sm', right ? 'right-4' : 'left-4']">
        <span :class="['grid place-items-center pb-[22%] [clip-path:polygon(0_0,100%_0,100%_100%,50%_78%,0_100%)]', fill, BOOK[size] || BOOK.md]">
          <Icon :name="icon || 'bookmark'" />
        </span>
        <span data-ribbon-text class="sr-only">{{ text }}</span>
      </span>
    </template>
    <slot />
  </div>
</template>
