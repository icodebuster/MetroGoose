<script setup>
/** <EmptyState icon="inbox" title="No quotes yet" text="..."><template #actions><Btn>New</Btn></template></EmptyState> */
import Icon from './Icon.vue'
defineProps({ icon: { type: String, default: 'inbox' }, title: { type: String, default: 'Nothing here yet' }, text: String, small: Boolean })
</script>
<template>
  <div :class="['text-center text-ink-3', small ? 'px-4 py-7' : 'px-6 py-12']">
    <div class="mx-auto mb-3.5 grid size-12 place-items-center rounded-xl border border-line bg-surface-3 text-ink-3 [&_svg]:size-[22px]"><Icon :name="icon" /></div>
    <h4 class="text-[15px] font-semibold text-ink">{{ title }}</h4>
    <p v-if="text || $slots.text" class="mx-auto mt-1.5 max-w-[420px] text-[13.5px]"><slot name="text">{{ text }}</slot></p>
    <div v-if="$slots.actions" class="mt-[18px] flex justify-center gap-2"><slot name="actions" /></div>
  </div>
</template>
