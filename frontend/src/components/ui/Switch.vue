<script setup>
/** <Switch v-model="on" /> or <Switch :checked="true" /> */
import { nextTick, ref, watch } from 'vue'
const props = defineProps({ checked: { type: Boolean, default: undefined }, disabled: Boolean })
const model = defineModel({ type: Boolean, default: undefined })
const on = ref(model.value ?? props.checked ?? false)
watch(() => props.checked, (v) => { if (v !== undefined) on.value = v })
watch(model, (v) => { if (v !== undefined) on.value = v })
// Controlled usage (:checked or v-model owned by the parent): the parent may refuse the change (a cancelled
// confirm dialog), so after the click the control snaps back to whatever the parent says.
const toggle = () => {
  if (props.disabled) return
  on.value = !on.value
  model.value = on.value
  nextTick(() => { if (props.checked !== undefined) on.value = props.checked; else if (model.value !== undefined) on.value = model.value })
}
</script>
<template>
  <button type="button" role="switch" :aria-checked="on" :disabled="disabled" :aria-disabled="disabled || undefined" @click="toggle"
    :class="['relative inline-block h-5 w-9 shrink-0 rounded-full transition-colors', on ? 'bg-brand-500' : 'bg-line-strong', disabled && 'opacity-50']">
    <span :class="['absolute top-0.5 size-4 rounded-full bg-white shadow-sm transition-all', on ? 'left-[18px]' : 'left-0.5']" />
  </button>
</template>
