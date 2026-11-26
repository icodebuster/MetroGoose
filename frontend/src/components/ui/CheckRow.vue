<script setup>
/** <CheckRow v-model="active" title="Active" desc="Inactive companies drop out of filters" boxed /> (or static :checked) */
import { ref, watch } from 'vue'
import Checkbox from './Checkbox.vue'
const props = defineProps({ title: String, desc: String, checked: Boolean, boxed: Boolean })
const model = defineModel({ type: Boolean, default: undefined })
const on = ref(model.value ?? props.checked)
watch(() => props.checked, (v) => (on.value = v))
watch(model, (v) => { if (v != null) on.value = v })
const toggle = () => { on.value = !on.value; model.value = on.value }
</script>
<template>
  <label :class="['flex cursor-pointer items-start gap-3', boxed ? 'rounded-[10px] border border-line bg-surface px-3.5 py-3' : 'py-0.5']" @click.prevent="toggle">
    <Checkbox :checked="on" class="mt-0.5" />
    <span><span class="block text-[13.5px] font-semibold text-ink">{{ title }}</span><span v-if="desc || $slots.default" class="mt-px block text-[12.5px] text-ink-3"><slot>{{ desc }}</slot></span></span>
  </label>
</template>
