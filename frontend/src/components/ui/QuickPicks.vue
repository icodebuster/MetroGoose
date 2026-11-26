<script setup>
/**
 * The "Quick pick" column shown beside the calendar in every date picker (single date and range),
 * so both pickers read the same way: calendar on the left, shortcuts on the right, each with its date.
 * <QuickPicks :items="[{ label: 'Today', hint: '6 Oct', on: true }]" @pick="(i) => ..." />
 * Items can be disabled: { label, hint, disabled: true, title: 'No future dates' }.
 * Under 640px the column becomes a row of chips above the calendar (the panel needs flex-col there: class="flex max-sm:flex-col").
 */
defineProps({ items: { type: Array, required: true }, title: { type: String, default: 'Quick pick' } })
const emit = defineEmits(['pick'])
</script>
<template>
  <div class="flex w-[192px] shrink-0 flex-col border-l border-line bg-surface-2/60 max-sm:order-first max-sm:w-0 max-sm:min-w-full max-sm:border-b max-sm:border-l-0">
    <div class="border-b border-line px-3 py-2.5 text-xs font-semibold text-ink-3 max-sm:hidden">{{ title }}</div>
    <div class="flex flex-1 flex-col gap-0.5 p-1.5 max-sm:flex-row max-sm:gap-1.5 max-sm:overflow-x-auto max-sm:px-3 max-sm:py-2 max-sm:[scrollbar-width:none]" :aria-label="title" role="group">
      <button v-for="(it, i) in items" :key="it.label" type="button" :disabled="it.disabled" :title="it.title" :aria-pressed="!!it.on" @click="emit('pick', i)"
        :class="['flex w-full items-center justify-between gap-2 whitespace-nowrap rounded-md px-2.5 py-1.5 text-left text-[12.5px] font-medium disabled:cursor-not-allowed disabled:opacity-40 max-sm:w-auto max-sm:shrink-0 max-sm:rounded-full max-sm:border',
          it.on ? 'bg-brand-500 text-on-brand max-sm:border-brand-500' : 'text-ink-2 hover:bg-surface hover:shadow-xs dark:hover:bg-surface-3 max-sm:border-line max-sm:bg-surface']">
        {{ it.label }}<span v-if="it.hint" :class="['num text-[11px]', it.on ? 'text-on-brand/80' : 'text-ink-4']">{{ it.hint }}</span>
      </button>
    </div>
  </div>
</template>
