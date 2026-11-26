<script setup>
/** Secondary navigation column + content. groups: [{ heading, items: [{ key, label, icon, to, count }] }]
 *  Items with `to` navigate; items without switch locally: <SubnavLayout :groups="groups" v-model:active="section">
 *  Below 1024px the column folds into wrapped pills above the content. */
import Icon from './Icon.vue'
defineProps({ groups: { type: Array, required: true } })
const active = defineModel('active', { type: String })
</script>
<template>
  <div class="grid grid-cols-[232px_minmax(0,1fr)] items-start gap-8 max-lg:grid-cols-1">
    <nav class="sticky top-[calc(84px+var(--proto-h))] flex max-h-[calc(var(--vh)-108px-var(--proto-h))] flex-col gap-0.5 overflow-y-auto [scrollbar-width:thin] max-lg:static max-lg:max-h-none max-lg:flex-row max-lg:flex-wrap">
      <template v-for="(g, gi) in groups" :key="g.heading || gi">
        <div v-if="g.heading" class="px-2.5 pb-1.5 pt-3.5 text-[11px] font-semibold uppercase tracking-[0.07em] text-ink-4 first:pt-0 max-lg:w-full">{{ g.heading }}</div>
        <component :is="it.to ? 'RouterLink' : 'button'" v-for="it in g.items" :key="it.key" v-bind="it.to ? { to: it.to } : { type: 'button', 'aria-current': it.key === active ? 'true' : undefined }" @click="!it.to && (active = it.key)"
          :class="['flex items-center gap-2.5 rounded-[7px] text-left text-[13.5px] [&_svg]:size-4', it.key === active
            ? 'border border-line bg-surface px-[9px] py-1.5 font-semibold text-ink shadow-sm [&_svg]:text-brand-600'
            : 'px-2.5 py-[7px] font-medium text-ink-3 hover:bg-surface-3 hover:text-ink']">
          <Icon v-if="it.icon" :name="it.icon" />{{ it.label }}
          <span v-if="it.count != null" class="ml-auto text-[11.5px] font-semibold text-ink-4">{{ it.count }}</span>
        </component>
      </template>
    </nav>
    <div class="min-w-0"><slot /></div>
  </div>
</template>
