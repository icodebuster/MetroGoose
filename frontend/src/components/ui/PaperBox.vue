<script setup>
/**
 * A tick box on a printed sheet: filled when the system already knows the answer, empty to tick by hand.
 * <PaperBox :on="item.packed" />   <PaperBox />   <PaperBox :on="line.done" label="Counter carcass built" />
 * on: ticked. size: the box in px (default 15). label: what the box is about, for screen readers ("Packed: ticked").
 * It is a picture of a box, not a control: nothing happens when it is clicked. Use Checkbox for one the user can change.
 */
import Icon from './Icon.vue'
defineProps({ on: Boolean, size: { type: Number, default: 15 }, label: String })
</script>
<template>
  <span role="img" :aria-label="`${label ? label + ': ' : ''}${on ? 'ticked' : 'not ticked'}`" :style="{ width: size + 'px', height: size + 'px' }"
    :class="['inline-grid shrink-0 place-items-center rounded-[3px] border-[1.5px] align-middle [print-color-adjust:exact]', on ? 'border-ink bg-ink text-surface' : 'border-ink-2']">
    <Icon v-if="on" name="check" :style="{ width: Math.round(size * 0.73) + 'px', height: Math.round(size * 0.73) + 'px' }" />
  </span>
</template>
