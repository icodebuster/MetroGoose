<script setup>
/**
 * <KanbanBoard :columns="[{ key, title, color, count, value, cards: [...], add: 'Add card', emptyText }]" :min-width="240">
 *   <template #card="{ card, column }"> custom card body </template>
 * </KanbanBoard>
 * Default card renders card.title / card.sub; card.to makes it a link.
 * The column's add button emits add(column); replace it with the #column-footer slot. Moving cards (drag, menus) is up to the page.
 */
import Icon from './Icon.vue'
defineProps({ columns: { type: Array, required: true }, minWidth: { type: Number, default: 240 } })
const emit = defineEmits(['add'])
</script>
<template>
  <div class="grid grid-flow-col gap-4 overflow-x-auto pb-2" :style="{ gridAutoColumns: `minmax(${minWidth}px, 1fr)` }">
    <div v-for="c in columns" :key="c.key || c.title" class="flex min-h-60 flex-col gap-2 rounded-xl border border-line bg-surface-3 p-2.5">
      <div class="flex items-center gap-2 px-1.5 pb-1.5 pt-1 text-[13px] font-semibold">
        <i class="size-2 shrink-0 rounded-full" :style="{ background: c.color || 'var(--color-ink-4)' }" />{{ c.title }}
        <span class="font-semibold text-ink-4">{{ c.count ?? c.cards.length }}</span>
        <span v-if="c.value" class="ml-auto text-[12.5px] font-medium text-ink-3">{{ c.value }}</span>
      </div>
      <template v-if="c.cards.length">
        <component :is="card.to ? 'RouterLink' : 'div'" v-for="(card, i) in c.cards" :key="i" :to="card.to"
          class="flex flex-col gap-2 rounded-[10px] border border-line bg-surface p-3 shadow-xs hover:shadow-md">
          <slot name="card" :card="card" :column="c">
            <div class="text-[13.5px] font-semibold leading-[19px]">{{ card.title }}</div>
            <div v-if="card.sub" class="text-[12.5px] text-ink-3">{{ card.sub }}</div>
          </slot>
        </component>
      </template>
      <div v-else class="px-2 py-6 text-center text-[13px] text-ink-3">{{ c.emptyText || 'No items' }}</div>
      <slot name="column-footer" :column="c">
        <button v-if="c.add" type="button" @click="emit('add', c)" class="inline-flex h-[30px] items-center gap-1.5 rounded-[7px] px-2.5 text-[12.5px] font-semibold text-ink-3 hover:bg-surface hover:text-ink [&_svg]:size-3.5"><Icon name="plus" />{{ c.add }}</button>
      </slot>
    </div>
  </div>
</template>
