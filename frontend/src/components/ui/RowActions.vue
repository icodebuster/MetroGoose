<script setup>
/**
 * Quiet icon buttons at the end of a table or list row. They stay faint until the row is hovered or focused.
 * <RowActions :actions="[{ icon: 'edit', title: 'Edit', to: `/companies/${row.id}/edit` }, { icon: 'copy', title: 'Duplicate', click: () => duplicate(row) },
 *   { icon: 'trash', title: 'Delete', danger: true, click: () => remove(row) }]" :max="2" />
 * actions: [{ icon, title, to | click, loading, danger, disabled, hidden, menu }]. title is the tooltip and the menu label, so it is required.
 * max: how many show as buttons (default 3); the rest fold into a "More" menu, with danger items under a separator.
 * menu: true sends one action to the menu whatever max is. hidden: true leaves it out (permissions).
 * always: full strength all the time, for rows without a hover state (cards, touch layouts). size: sm (default) | md.
 * Clicks never reach the row, so a row link does not fire. The fade needs `group/row` on the row (DataTable rows have it).
 */
import { computed } from 'vue'
import Btn from './Btn.vue'
import Dropdown from './Dropdown.vue'
const props = defineProps({ actions: { type: Array, required: true }, max: { type: Number, default: 3 }, always: Boolean, size: { type: String, default: 'sm' }, moreTitle: { type: String, default: 'More actions' } })
const live = computed(() => props.actions.filter((a) => a && !a.hidden))
const shown = computed(() => live.value.filter((a) => !a.menu).slice(0, Math.max(0, props.max)))
const rest = computed(() => live.value.filter((a) => !shown.value.includes(a)))
const menu = computed(() => {
  const item = (a) => ({ label: a.title, icon: a.icon, to: a.to, click: a.click ? () => a.click(a) : undefined, danger: a.danger, disabled: a.disabled || a.loading })
  const safe = rest.value.filter((a) => !a.danger).map(item), danger = rest.value.filter((a) => a.danger).map(item)
  return safe.length && danger.length ? [...safe, '-', ...danger] : [...safe, ...danger]
})
const DANGER = '!text-red-700 hover:!bg-red-50 dark:!text-red-300 dark:hover:!bg-red-500/15'
</script>
<template>
  <div v-if="live.length" :class="['flex items-center justify-end gap-0.5', !always && 'opacity-55 transition-opacity focus-within:opacity-100 hover:opacity-100 group-hover/row:opacity-100']" @click.stop>
    <Btn v-for="a in shown" :key="a.title" variant="ghost" :size="size" :icon="a.icon" :title="a.title" :to="a.to" :loading="a.loading" :disabled="a.disabled"
      :class="a.danger && DANGER" @click.stop="a.click && a.click(a)" />
    <Dropdown v-if="rest.length" :items="menu" :size="size" variant="ghost" :title="moreTitle" />
  </div>
</template>
