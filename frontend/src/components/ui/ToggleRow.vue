<script setup>
/** <ToggleRow v-model="on" title="Email me" desc="..." /> (or static :checked) - use inside a Card; rows divide themselves. */
import Switch from './Switch.vue'
defineProps({ title: String, desc: String, checked: Boolean, disabled: Boolean })
const model = defineModel({ type: Boolean, default: undefined })
</script>
<template>
  <div class="flex items-start justify-between gap-4 border-b border-line py-3.5 last:border-b-0">
    <div class="min-w-0">
      <div class="text-[13.5px] font-semibold text-ink"><slot name="title">{{ title }}</slot></div>
      <div v-if="desc" class="mt-0.5 text-[13px] text-ink-3">{{ desc }}</div>
      <slot />
    </div>
    <slot name="control"><Switch v-if="model != null" v-model="model" :disabled="disabled" /><Switch v-else :checked="checked" :disabled="disabled" /></slot>
  </div>
</template>
