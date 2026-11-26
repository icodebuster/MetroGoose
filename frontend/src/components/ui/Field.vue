<script setup>
/** <Field label="Company name" req hint="..." :span="2"><TextInput v-model="name" /></Field>  span: 2 | 'all' */
import { inject, onBeforeUnmount, onMounted } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ label: String, hint: String, req: Boolean, opt: Boolean, err: String, tip: String, span: [Number, String] })
// Count required fields so the page header (or modal) can show "Fields marked * are required." at the top.
const formMeta = inject('formMeta', null)
onMounted(() => { if (props.req && formMeta) formMeta.required++ })
onBeforeUnmount(() => { if (props.req && formMeta) formMeta.required-- })
</script>
<template>
  <div :class="['flex min-w-0 flex-col gap-1.5', span === 2 && 'col-span-2', span === 'all' && 'col-span-full']">
    <label v-if="label || $slots.label" class="flex items-center gap-1.5 text-[13px] font-semibold text-ink-2">
      <slot name="label">{{ label }}</slot>
      <span v-if="req" class="text-red-600 dark:text-red-400">*</span>
      <span v-if="opt" class="font-medium text-ink-4">Optional</span>
      <span v-if="tip" :title="tip" class="text-ink-4 [&_svg]:size-3.5"><Icon name="info" /></span>
    </label>
    <slot />
    <div v-if="hint || $slots.hint" class="text-[12.5px] leading-[17px] text-ink-3"><slot name="hint">{{ hint }}</slot></div>
    <div v-if="err" class="text-[12.5px] text-red-700 dark:text-red-300">{{ err }}</div>
  </div>
</template>
