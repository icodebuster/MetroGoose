<script setup>
/**
 * A responsive grid of cards: as many columns as fit the space it is given, never the screen width.
 * <CardGrid min="240px" :loading="loading" :empty="!items.length">
 *   <EntityCard v-for="p in items" :key="p.id" :title="p.name" ... />
 *   <template #empty><EmptyState title="No products match" /></template>
 * </CardGrid>
 * min: the narrowest a card may be (any CSS length, default 240px). Cards share the row equally and wrap when they would get narrower.
 *   A card is never wider than the grid, so one column is used on a phone.
 * gap: the space between cards (any CSS length, default 16px).
 * list: one column of rows instead of a grid. EntityCard inside follows by itself and lays out as a row, so a grid / list switch
 *   only has to flip this one prop.
 * loading: shows skeleton cards in place of the content. skeletons: how many (default 6). skeleton-cover: give them a cover block,
 *   to match cards that have one.
 * empty: true when there is nothing to show. The #empty slot is drawn in place of the grid (default: a plain "Nothing to show").
 * label: names the list for screen readers ("Products"). The grid is a list and each EntityCard a list item, so the count is announced.
 * Slots: default (the cards), #empty.
 */
import { computed, provide } from 'vue'
import Skeleton from './Skeleton.vue'
import EmptyState from './EmptyState.vue'
const props = defineProps({
  min: { type: String, default: '240px' },
  gap: { type: String, default: '16px' },
  list: Boolean,
  loading: Boolean,
  skeletons: { type: Number, default: 6 },
  skeletonCover: Boolean,
  empty: Boolean,
  label: String,
})
provide('cardGrid', { list: computed(() => props.list) })
const style = computed(() => (props.list
  ? { gap: `min(${props.gap}, 8px)` }
  : { gap: props.gap, gridTemplateColumns: `repeat(auto-fill, minmax(min(100%, ${props.min}), 1fr))` }))
</script>
<template>
  <div v-if="loading" data-card-grid role="status" aria-busy="true" :class="['relative min-w-0', list ? 'flex flex-col' : 'grid']" :style="style">
    <span class="sr-only">Loading{{ label ? ' ' + label : '' }}</span>
    <div v-for="i in skeletons" :key="i" aria-hidden="true" data-card-skeleton class="min-w-0 overflow-hidden rounded-xl border border-line bg-surface">
      <div v-if="list" class="flex items-center gap-3 px-4 py-3">
        <Skeleton variant="circle" size="36px" />
        <Skeleton :lines="2" width="320px" />
      </div>
      <template v-else>
        <Skeleton v-if="skeletonCover" variant="rect" height="112px" class="[&>span]:!rounded-none" />
        <div class="p-4">
          <div class="flex items-center gap-3">
            <Skeleton v-if="!skeletonCover" variant="circle" size="36px" />
            <Skeleton :lines="2" />
          </div>
          <div class="mt-4 flex gap-2">
            <Skeleton width="72px" height="18px" />
            <Skeleton width="56px" height="18px" />
          </div>
        </div>
      </template>
    </div>
  </div>
  <div v-else-if="empty" data-card-grid data-empty class="min-w-0 rounded-xl border border-dashed border-line-strong bg-surface">
    <slot name="empty"><EmptyState title="Nothing to show" small /></slot>
  </div>
  <div v-else data-card-grid role="list" :aria-label="label" :data-list="list || undefined" :class="['min-w-0', list ? 'flex flex-col' : 'grid']" :style="style"><slot /></div>
</template>
