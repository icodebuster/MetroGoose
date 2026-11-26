<script setup>
/**
 * Selection bar for a table or list: how many rows are ticked, the actions for them, and a way out.
 * <BulkBar :count="selected.size" :total="rows.length" noun="company" plural="companies" @clear="selected.clear()" @select-all="selectAll">
 *   <Btn size="sm" icon="tag" @click="setType">Set type</Btn><Btn size="sm" variant="danger" icon="trash" @click="removeSelected">Delete</Btn>
 * </BulkBar>
 * It renders nothing while count is 0, so it can sit in the page permanently. Default slot: the action buttons.
 * total: with it, "Select all 82" is offered until everything is selected. noun / plural: what is being counted (default item / items).
 * floating: a raised bar that sticks to the bottom of its scroll container (long tables); make it a direct child of the element that scrolls.
 * bare: no border or tint, for inside a <Toolbar>.
 * Emits `clear` and `select-all`; the page owns the selection.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ count: { type: Number, default: 0 }, total: Number, noun: { type: String, default: 'item' }, plural: String, floating: Boolean, bare: Boolean })
defineEmits(['clear', 'select-all'])
const many = computed(() => props.plural || props.noun + 's')
const what = computed(() => (props.count === 1 ? props.noun : many.value))
const all = computed(() => props.total != null && props.count >= props.total && props.total > 0)
const LINK = 'rounded font-semibold text-brand-700 hover:underline focus-visible:focus-ring'
</script>
<template>
  <Transition enter-from-class="opacity-0 translate-y-1" enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none">
    <div v-if="count > 0" role="region" aria-label="Bulk actions"
      :class="['flex min-w-0 flex-wrap items-center gap-x-3 gap-y-2 text-[13px]',
        floating ? 'sticky bottom-3 z-[5] mx-auto my-3 w-fit max-w-[calc(100%-1.5rem)] rounded-xl border border-line bg-surface/95 px-3 py-2.5 shadow-lg backdrop-blur'
          : bare ? '' : 'rounded-[10px] border border-brand-200 bg-brand-50 px-3 py-2']">
      <span class="flex min-w-0 items-center gap-2" aria-live="polite">
        <span class="num grid h-[22px] min-w-[22px] shrink-0 place-items-center rounded-md bg-brand-500 px-1.5 text-[12px] font-bold text-on-brand">{{ count }}</span>
        <span class="font-medium text-ink-2">{{ what }} selected<span v-if="all && count > 1" class="font-normal text-ink-3">, all of them</span></span>
      </span>
      <button v-if="total != null && !all" type="button" :class="LINK" @click="$emit('select-all')">Select all {{ total }}</button>
      <span class="min-w-2 flex-1" />
      <!-- Clear travels with the actions, so on a narrow screen it wraps beside the last button instead of onto a line of its own. -->
      <div class="flex min-w-0 flex-wrap items-center gap-2">
        <slot />
        <button type="button" title="Clear the selection" @click="$emit('clear')"
          class="inline-flex h-[30px] shrink-0 items-center gap-1 rounded-[7px] px-2 text-[12.5px] font-semibold text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring [&_svg]:size-3.5"><Icon name="x" />Clear</button>
      </div>
    </div>
  </Transition>
</template>
