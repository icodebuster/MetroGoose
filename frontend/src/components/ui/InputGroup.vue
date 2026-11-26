<script setup>
/**
 * Joins several controls into one field: an input with a button on the end, a select on the front, a static addon, two inputs side by side.
 * <InputGroup aria-label="Promo code"><TextInput v-model="code" placeholder="Promo code" /><Btn @click="apply">Apply</Btn></InputGroup>
 * <InputGroup aria-label="Budget"><SelectMenu v-model="currency" :options="['AUD', 'NZD']" aria-label="Currency" /><TextInput v-model="amount" numeric /></InputGroup>
 * Put the controls straight inside it: TextInput, NumberInput, MoneyInput, SelectMenu, SelectInput, Btn and InputAddon (static text or an icon).
 * Each keeps its own behaviour and its own v-model. The group only squares off the inner corners, shares the borders between neighbours
 * and lifts the focused part above the others, so its focus ring is never cut by a neighbour.
 * Inputs share the free width equally; buttons, select menus and addons take the width of their content. Fix a width with the child's own
 * `width` prop or a class (class="!w-28 shrink-0").
 * size: md (default, 38px) or sm (32px). It sets the height of every part, so the children need no size of their own.
 * error: draws the fields, selects and addons with a red border (buttons keep theirs). Put the message in the Field around the group.
 * disabled: dims the whole group and takes it out of reach of the mouse, the keyboard and screen readers (inert). It is the look and the
 * lock only: the children do not get their own grey disabled style, so pass disabled to a single child when just that part is locked.
 * stack: when the group itself is narrower than 384px the parts stack, each full width with all its corners. It needs room to measure,
 * so a stacking group always fills its parent.
 * width: a CSS width for the whole group ('320px'). Without it the group fills its parent.
 * The group has role="group": give it aria-label or aria-labelledby, and give each part without visible text its own aria-label.
 */
import { computed } from 'vue'
const props = defineProps({
  size: { type: String, default: 'md' },
  error: Boolean,
  disabled: Boolean,
  stack: Boolean,
  width: String,
})

// Every rule is a selector on the group's children, so the kit controls are used as they are.
// A MoneyInput keeps its border one level down (a wrapper around the field), which the ">*>.rounded-lg.border" rules reach.
const BASE = 'flex items-stretch [&>*]:min-w-0 [&>*]:!h-auto [&>[data-select-menu]]:shrink-0 [&>:is(button,a):not([aria-haspopup])]:shrink-0 [&>*>.rounded-lg.border]:h-full [&>div:not(.border):not([style*=width])]:flex-1 '
  + '[&>*:focus-within]:!z-10 [&>[data-open]]:!z-10 [&>[aria-expanded=true]]:!z-10'
const JOIN = '[&>*:not(:first-child)]:-ml-px [&>*:not(:first-child)]:rounded-l-none [&>*:not(:last-child)]:rounded-r-none '
  + '[&>*:not(:first-child)>.rounded-lg.border]:rounded-l-none [&>*:not(:last-child)>.rounded-lg.border]:rounded-r-none '
  + '[&>*:not(:first-child)_[class*=rounded-l-]]:rounded-l-none [&>*:not(:last-child)_[class*=rounded-r-]]:rounded-r-none'
// The same joins, from 384px of group width up; below that the parts are a column with a gap.
const JOIN_WIDE = 'flex-col gap-2 @sm:flex-row @sm:gap-0 '
  + '@sm:[&>*:not(:first-child)]:-ml-px @sm:[&>*:not(:first-child)]:rounded-l-none @sm:[&>*:not(:last-child)]:rounded-r-none '
  + '@sm:[&>*:not(:first-child)>.rounded-lg.border]:rounded-l-none @sm:[&>*:not(:last-child)>.rounded-lg.border]:rounded-r-none '
  + '@sm:[&>*:not(:first-child)_[class*=rounded-l-]]:rounded-l-none @sm:[&>*:not(:last-child)_[class*=rounded-r-]]:rounded-r-none'
const SIZE = {
  md: '[&>*]:min-h-[38px] [&>[data-select-menu]]:text-sm',
  sm: '[&>*]:!min-h-8 [&>*>.rounded-lg.border]:!min-h-8 [&>div]:!text-[13px] [&>span]:!text-[13px] [&>label]:!text-[13px] [&>[data-select-menu]]:!text-[13px]',
}
// Fields, selects and addons turn red; a button keeps its own border. The red parts sit above a neighbouring button so the shared edge stays red.
const ERROR = '[&>:is(div,span,label,[aria-haspopup])]:z-[1] '
  + '[&>:is(div,span,label,[aria-haspopup]):not(:focus-within,[data-open],[aria-expanded=true])]:border-red-300 '
  + 'dark:[&>:is(div,span,label,[aria-haspopup]):not(:focus-within,[data-open],[aria-expanded=true])]:border-red-500/60 '
  + '[&>div:not(:focus-within)>.rounded-lg.border]:border-red-300 dark:[&>div:not(:focus-within)>.rounded-lg.border]:border-red-500/60'
const row = computed(() => [BASE, props.stack ? JOIN_WIDE : JOIN, SIZE[props.size] || SIZE.md, props.error && ERROR])
</script>
<template>
  <div role="group" data-input-group :data-error="error || undefined" :aria-disabled="disabled || undefined" :inert="disabled || undefined"
    :class="['min-w-0 max-w-full', width ? 'shrink-0' : 'w-full', stack && '@container', disabled && 'opacity-60']" :style="width && { width }">
    <div :class="row"><slot /></div>
  </div>
</template>
