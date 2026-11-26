<script setup>
/** Underline tabs. items: [{ key, label, to, count, icon }]
 *  Tabs with `to` navigate; others switch locally: <Tabs :items="tabs" v-model:active="tab" /> */
import Icon from './Icon.vue'
defineProps({ items: { type: Array, required: true } })
const active = defineModel('active', { type: String })
</script>
<template>
  <nav class="mb-6 flex gap-1 overflow-x-auto border-b border-line [scrollbar-width:none]">
    <component :is="t.to ? 'RouterLink' : 'button'" v-for="t in items" :key="t.key" :to="t.to" :type="t.to ? undefined : 'button'" :aria-current="t.key === active ? 'page' : undefined" @click="!t.to && (active = t.key)"
      :class="['-mb-px inline-flex h-[42px] items-center gap-2 whitespace-nowrap border-b-2 px-3 [&_svg]:size-4',
        t.key === active ? 'border-brand-500 font-semibold text-brand-700' : 'border-transparent font-medium text-ink-3 hover:text-ink']">
      <Icon v-if="t.icon" :name="t.icon" />{{ t.label }}
      <span v-if="t.count != null" :class="['rounded-full px-[7px] py-px text-[11.5px] font-semibold', t.key === active ? 'bg-brand-50 text-brand-700' : 'bg-surface-3 text-ink-3']">{{ t.count }}</span>
    </component>
  </nav>
</template>
