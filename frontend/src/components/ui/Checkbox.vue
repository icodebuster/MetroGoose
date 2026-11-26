<script setup>
/** <Checkbox v-model="on" /> or <Checkbox :checked="true" /> (static) */
import { nextTick, ref, watch } from 'vue'
import Icon from './Icon.vue'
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
  <button type="button" role="checkbox" :aria-checked="on" :disabled="disabled" :aria-disabled="disabled || undefined" @click="toggle"
    :class="['inline-grid size-4 shrink-0 place-items-center rounded border-[1.5px] align-middle', on ? 'border-brand-500 bg-brand-500 text-on-brand' : 'border-line-strong bg-surface', disabled && 'opacity-50']">
    <Icon v-if="on" name="check" class="!size-3" />
  </button>
</template>
