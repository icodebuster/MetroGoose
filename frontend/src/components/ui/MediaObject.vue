<script setup>
/**
 * A visual beside a block of text: title, a meta line, body text and actions. For a product, a review, a news item, a supplier summary.
 * <MediaObject image="/stand-a12.jpg" title="Stand A12, Trade show 2026" meta="MCEC · 6 x 9 m island" :clamp="2">
 *   Double-deck stand with a hospitality lounge...
 *   <template #actions><Btn size="sm">Open project</Btn></template>
 * </MediaObject>
 * It stands on its own and carries a body. For a compact, one-line row in a divided list use ItemList and ListItem.
 * Visual, the first one given wins: #media slot | image (with image-alt) | avatar="Name" | icon (+ tone: gray, green, amber, red, blue, violet, teal, orange).
 *   An image that fails to load falls back to a picture tile. ratio: square (default) | wide (4:3) | tall (3:4), for the image.
 * title, meta (one muted line under the title) and text (the body); the default slot replaces text when the body needs markup.
 * size: sm | md (default) | lg. It scales the visual and the type.
 * align: top (default) | center, how the visual sits against the text. reverse: the visual goes on the right.
 * clamp: cut the body after that many lines (0 = show it all).
 * to (a route) or href: the whole block is one link. The title is the link and its hit area covers the block; buttons in #actions still work.
 * stack: on a narrow container (under about 350px) the visual moves above the text. The block then takes the full width of its parent.
 * Nesting: put more MediaObjects in #nested (replies under a review); they sit under the body, in line with the text.
 * Slots: #media, #title, #meta, default (body), #actions, #nested.
 */
import { computed, ref, watch } from 'vue'
import Avatar from './Avatar.vue'
import Icon from './Icon.vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({
  title: String,
  meta: String,
  text: String,
  image: String,
  imageAlt: { type: String, default: '' },
  ratio: { type: String, default: 'square' },
  avatar: String,
  icon: String,
  tone: String,
  size: { type: String, default: 'md' },
  align: { type: String, default: 'top' },
  reverse: Boolean,
  clamp: { type: Number, default: 0 },
  to: String,
  href: String,
  stack: Boolean,
})
const broken = ref(false)
watch(() => props.image, () => { broken.value = false })

const S = {
  sm: { gap: 'gap-2.5', img: 'w-10', tile: 'size-8 rounded-lg [&_svg]:size-4', av: 'md', title: 'text-[13px] leading-[18px]', meta: 'text-[12px] leading-4', body: 'text-[12.5px] leading-[18px]' },
  md: { gap: 'gap-3', img: 'w-16', tile: 'size-10 rounded-[10px] [&_svg]:size-5', av: 'lg', title: 'text-sm leading-5', meta: 'text-[12.5px] leading-[18px]', body: 'text-[13.5px] leading-5' },
  lg: { gap: 'gap-4', img: 'w-24', tile: 'size-12 rounded-xl [&_svg]:size-6', av: 'xl', title: 'text-base leading-6', meta: 'text-[13px] leading-5', body: 'text-sm leading-[22px]' },
}
const RATIO = { square: 'aspect-square', wide: 'aspect-[4/3]', tall: 'aspect-[3/4]' }
const s = computed(() => S[props.size] || S.md)
const linked = computed(() => !!(props.to || props.href))
const clampStyle = computed(() => (props.clamp > 0 ? { display: '-webkit-box', WebkitBoxOrient: 'vertical', WebkitLineClamp: props.clamp, overflow: 'hidden' } : null))
</script>
<template>
  <div data-media-object :class="['min-w-0', stack && '@container w-full']">
    <div :class="['group/mo relative flex min-w-0', s.gap, align === 'center' ? 'items-center' : 'items-start',
      stack ? (reverse ? 'flex-col @[22rem]:flex-row-reverse' : 'flex-col @[22rem]:flex-row') : reverse && 'flex-row-reverse',
      stack && '@max-[22rem]:!items-start']">
      <div v-if="$slots.media || image || avatar || icon" class="shrink-0" data-media-visual>
        <slot name="media">
          <template v-if="image">
            <img v-if="!broken" :src="image" :alt="imageAlt" loading="lazy" :class="['block rounded-lg border border-line bg-surface-3 object-cover', s.img, RATIO[ratio] || RATIO.square]" @error="broken = true" />
            <div v-else :role="imageAlt ? 'img' : undefined" :aria-label="imageAlt || undefined" :class="['grid place-items-center rounded-lg border border-line bg-surface-3 text-ink-4', s.img, RATIO[ratio] || RATIO.square]"><Icon name="image" /></div>
          </template>
          <Avatar v-else-if="avatar" :name="avatar" :size="s.av" />
          <div v-else :class="['grid place-items-center', s.tile, tone ? toneOf(tone).soft : 'bg-surface-3 text-ink-2']"><Icon :name="icon" /></div>
        </slot>
      </div>
      <div class="min-w-0 flex-1">
        <div v-if="title || $slots.title" :class="['font-semibold text-ink [overflow-wrap:anywhere]', s.title]">
          <!-- The link's ::after covers the whole block, so the block is one target but the markup stays a plain link. -->
          <component :is="to ? 'RouterLink' : 'a'" v-if="linked" v-bind="to ? { to } : { href }" data-media-link
            class="rounded outline-none after:absolute after:inset-0 after:rounded-lg after:content-[''] group-hover/mo:text-brand-700 focus-visible:after:focus-ring"><slot name="title">{{ title }}</slot></component>
          <slot v-else name="title">{{ title }}</slot>
        </div>
        <div v-if="meta || $slots.meta" :class="['text-ink-3 [overflow-wrap:anywhere]', s.meta]"><slot name="meta">{{ meta }}</slot></div>
        <div v-if="text || $slots.default" data-media-body :class="['text-ink-2 [overflow-wrap:anywhere]', s.body, (title || $slots.title || meta || $slots.meta) && 'mt-1']" :style="clampStyle"><slot>{{ text }}</slot></div>
        <div v-if="$slots.actions" class="relative z-[1] mt-2.5 flex flex-wrap items-center gap-2"><slot name="actions" /></div>
        <div v-if="$slots.nested" :class="['relative z-[1] mt-4 flex flex-col', size === 'sm' ? 'gap-3' : 'gap-4']"><slot name="nested" /></div>
      </div>
    </div>
  </div>
</template>
