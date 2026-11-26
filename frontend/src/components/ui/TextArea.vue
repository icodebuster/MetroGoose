<script setup>
/**
 * Multi-line text. <TextArea v-model="notes" :rows="3" placeholder="Anything the build crew should know?" />
 * mono for code or JSON. error draws a red border (pair it with <Field :err>). disabled, readonly and maxlength pass through to the textarea.
 */
import { ref, watch } from 'vue'
const props = defineProps({ value: String, placeholder: String, rows: { type: Number, default: 4 }, mono: Boolean, error: Boolean })
const model = defineModel({ type: String })
const local = ref(model.value ?? props.value ?? '')
watch(local, (v) => (model.value = v))
watch(model, (v) => { if ((v ?? '') !== local.value) local.value = v ?? '' })
</script>
<template>
  <textarea v-model="local" :rows="rows" :placeholder="placeholder"
    :class="['w-full resize-y rounded-lg border bg-surface px-3 py-2.5 text-sm leading-[21px] text-ink shadow-xs outline-none placeholder:text-ink-4 focus:border-brand-500 focus:focus-ring read-only:bg-surface-2 read-only:text-ink-3 read-only:shadow-none',
      error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', mono && 'font-mono text-[13px]']" />
</template>
