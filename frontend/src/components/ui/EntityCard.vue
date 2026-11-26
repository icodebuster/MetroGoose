<script setup>
/**
 * A card for one record among many in a CardGrid: a product, a person, a show, a file. For a section of a page, use Card.
 * <EntityCard title="Lightbox 3 m" sub="Hire, per show" cover-icon="image" tone="blue" to="/products/41" v-model:selected="picked" selectable
 *   :meta="[{ icon: 'ruler', text: '3 x 2.4 m' }, { icon: 'package', text: '12 in stock' }]">
 *   <template #badges><Badge tone="green">In stock</Badge></template>
 *   <template #footer><Btn size="sm">Add to quote</Btn></template>
 *   <template #more><Dropdown :items="actions" size="sm" variant="ghost" /></template>
 * </EntityCard>
 * title, sub: the record's name and one line under it. Both are cut to one line (title-lines="2" lets the title wrap to two).
 * cover: an image address for the top of the card. cover-icon: no image, a tinted block with that icon. Or draw your own in #cover.
 *   cover-alt: the image's description (leave empty when the title says it all). cover-height: any CSS length (default 112px).
 * avatar: a person's or company's name, drawn as an initials Avatar beside the title. icon: an icon tile instead.
 * tone: colours the icon tile and the cover-icon block: gray (default) | green | amber | red | blue | violet | teal | orange.
 * meta: two to four short facts under the title: strings, or { icon, text, title }. Each is cut to one line.
 * to: a route. The whole card becomes the link (the title is the real link, stretched over the card), and the buttons, menu and
 *   checkbox inside still work on their own. href: the same for a plain address. clickable: no link, the card emits `open` instead.
 * selectable: shows a checkbox (v-model:selected). A selected card has a brand ring.
 * disabled: dimmed, not a link, cannot be opened or selected. What you put in #footer and #more is yours to disable.
 * row: lay it out as one row instead of a card. Inside <CardGrid list> this happens by itself. In a row the facts and badges move
 *   beside the title when there is room, and under it when there is not.
 * Slots: default (extra body content, card layout only), #cover, #badges, #meta, #footer (actions), #more (a menu, top right).
 * Events: open (clickable cards), update:selected.
 */
import { computed, inject } from 'vue'
import Icon from './Icon.vue'
import Avatar from './Avatar.vue'
import Checkbox from './Checkbox.vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({
  title: { type: String, required: true },
  sub: String,
  titleLines: { type: [Number, String], default: 1 },
  cover: String,
  coverAlt: { type: String, default: '' },
  coverIcon: String,
  coverHeight: { type: String, default: '112px' },
  avatar: String,
  icon: String,
  tone: { type: String, default: 'gray' },
  meta: { type: Array, default: () => [] },
  to: String,
  href: String,
  clickable: Boolean,
  selectable: Boolean,
  disabled: Boolean,
  row: { type: Boolean, default: undefined },
})
const emit = defineEmits(['open'])
const selected = defineModel('selected', { type: Boolean, default: false })

const grid = inject('cardGrid', null)
const asRow = computed(() => props.row ?? grid?.list.value ?? false)
const t = computed(() => toneOf(props.tone))
const facts = computed(() => props.meta.filter(Boolean).map((m) => (typeof m === 'string' ? { text: m } : m)))
const linkTag = computed(() => (props.disabled ? 'span' : props.to ? 'RouterLink' : props.href ? 'a' : props.clickable ? 'button' : 'span'))
const live = computed(() => linkTag.value !== 'span')
const linkAttrs = computed(() => (linkTag.value === 'RouterLink' ? { to: props.to } : linkTag.value === 'a' ? { href: props.href } : linkTag.value === 'button' ? { type: 'button' } : {}))
function onOpen() { if (linkTag.value === 'button') emit('open') }
</script>
<template>
  <div data-entity-card :role="grid ? 'listitem' : undefined" :data-selected="selected || undefined" :aria-disabled="disabled || undefined"
    :class="['relative min-w-0 rounded-xl border bg-surface shadow-xs', asRow ? '@container' : 'flex flex-col',
      selected ? 'border-brand-500 ring-2 ring-brand-500/60' : 'border-line',
      disabled && 'opacity-60',
      live && 'transition-[translate,box-shadow,border-color] duration-150 hover:border-line-strong hover:shadow-md motion-reduce:transition-none has-[[data-entity-link]:focus-visible]:focus-ring',
      live && !asRow && 'hover:-translate-y-0.5 motion-reduce:hover:translate-y-0',
      live && selected && 'hover:border-brand-500']">

    <!-- Row layout: one line in a list -->
    <div v-if="asRow" class="flex min-w-0 items-center gap-3 px-3 py-2.5 sm:px-4">
      <Checkbox v-if="selectable" v-model="selected" :disabled="disabled" :aria-label="`Select ${title}`" class="relative z-[1]" />
      <div v-if="cover || coverIcon || $slots.cover" class="relative size-11 shrink-0 overflow-hidden rounded-lg">
        <slot name="cover">
          <img v-if="cover" :src="cover" :alt="coverAlt" class="size-full object-cover" />
          <div v-else :class="['grid size-full place-items-center', t.soft]"><Icon :name="coverIcon" /></div>
        </slot>
      </div>
      <Avatar v-else-if="avatar" :name="avatar" class="!size-9" />
      <div v-else-if="icon" :class="['grid size-9 shrink-0 place-items-center rounded-[10px]', tone === 'gray' ? 'bg-surface-3 text-ink-2' : t.soft]"><Icon :name="icon" /></div>
      <div class="flex min-w-0 flex-1 flex-col gap-1 @2xl:flex-row @2xl:items-center @2xl:gap-4">
        <div class="min-w-0 @2xl:flex-1">
          <h3 class="truncate text-[14px] font-semibold leading-5 text-ink">
            <component :is="linkTag" v-bind="linkAttrs" :data-entity-link="live || undefined" :class="live && 'outline-none after:absolute after:inset-0 after:rounded-xl'" @click="onOpen">{{ title }}</component>
          </h3>
          <p v-if="sub" class="truncate text-[12.5px] leading-[18px] text-ink-3">{{ sub }}</p>
        </div>
        <div v-if="$slots.badges" class="flex shrink-0 flex-wrap items-center gap-1.5"><slot name="badges" /></div>
        <div v-if="facts.length || $slots.meta" class="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-0.5 text-[12.5px] leading-[18px] text-ink-3 @2xl:max-w-[46%] @2xl:shrink-0 @2xl:flex-nowrap">
          <slot name="meta">
            <span v-for="(m, i) in facts" :key="i" :title="m.title" class="inline-flex min-w-0 max-w-full items-center gap-1"><Icon v-if="m.icon" :name="m.icon" class="!size-3.5 text-ink-4" /><span class="truncate">{{ m.text }}</span></span>
          </slot>
        </div>
      </div>
      <div v-if="$slots.footer" class="relative z-[1] flex shrink-0 items-center gap-2"><slot name="footer" /></div>
      <div v-if="$slots.more" class="relative z-[1] -mr-1.5 shrink-0"><slot name="more" /></div>
    </div>

    <!-- Card layout -->
    <div v-else class="flex min-w-0 flex-1 flex-col">
      <div v-if="cover || coverIcon || $slots.cover" class="relative shrink-0 overflow-hidden rounded-t-[11px] border-b border-line" :style="{ height: coverHeight }">
        <slot name="cover">
          <img v-if="cover" :src="cover" :alt="coverAlt" class="size-full object-cover" />
          <div v-else :class="['grid size-full place-items-center [&_svg]:size-8', t.soft]"><Icon :name="coverIcon" /></div>
        </slot>
      </div>
      <!-- Over a cover the checkbox gets its own chip, so it reads on any picture -->
      <span v-if="selectable && (cover || coverIcon || $slots.cover)" class="absolute left-2.5 top-2.5 z-[1] grid size-7 place-items-center rounded-lg bg-surface shadow-sm">
        <Checkbox v-model="selected" :disabled="disabled" :aria-label="`Select ${title}`" />
      </span>
      <div class="flex min-w-0 flex-1 flex-col gap-3 p-4">
        <div class="flex min-w-0 items-start gap-3">
          <Checkbox v-if="selectable && !(cover || coverIcon || $slots.cover)" v-model="selected" :disabled="disabled" :aria-label="`Select ${title}`" class="relative z-[1] mt-0.5" />
          <Avatar v-if="avatar" :name="avatar" class="!size-9" />
          <div v-else-if="icon" :class="['grid size-9 shrink-0 place-items-center rounded-[10px]', tone === 'gray' ? 'bg-surface-3 text-ink-2' : t.soft]"><Icon :name="icon" /></div>
          <div class="min-w-0 flex-1">
            <h3 :class="['text-[14.5px] font-semibold leading-5 text-ink', Number(titleLines) > 1 ? 'line-clamp-2 break-words' : 'truncate']">
              <component :is="linkTag" v-bind="linkAttrs" :data-entity-link="live || undefined" :class="live && 'text-left outline-none after:absolute after:inset-0 after:rounded-xl'" @click="onOpen">{{ title }}</component>
            </h3>
            <p v-if="sub" class="mt-0.5 truncate text-[12.5px] leading-[18px] text-ink-3">{{ sub }}</p>
          </div>
          <div v-if="$slots.more" class="relative z-[1] -mr-1.5 -mt-1 shrink-0"><slot name="more" /></div>
        </div>
        <div v-if="$slots.badges" class="flex flex-wrap items-center gap-1.5"><slot name="badges" /></div>
        <div v-if="$slots.default" class="min-w-0 text-[13px] leading-5 text-ink-2"><slot /></div>
        <div v-if="facts.length || $slots.meta" class="mt-auto flex min-w-0 flex-wrap items-center gap-x-3.5 gap-y-1 text-[12.5px] leading-[18px] text-ink-3">
          <slot name="meta">
            <span v-for="(m, i) in facts" :key="i" :title="m.title" class="inline-flex min-w-0 max-w-full items-center gap-1"><Icon v-if="m.icon" :name="m.icon" class="!size-3.5 text-ink-4" /><span class="truncate">{{ m.text }}</span></span>
          </slot>
        </div>
      </div>
      <div v-if="$slots.footer" class="relative z-[1] flex min-w-0 flex-wrap items-center gap-2 rounded-b-[11px] border-t border-line bg-surface-2 px-4 py-2.5"><slot name="footer" /></div>
    </div>
  </div>
</template>
