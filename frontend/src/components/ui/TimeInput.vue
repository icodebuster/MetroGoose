<script setup>
/**
 * Time picker: searchable list in 15-minute steps. <TimeInput v-model="start" value="7:30 am" placeholder="Select time..." />
 * v-model is the display string ('7:30 am'). step: 15 (default), 30 or 60 minutes.
 * min / max trim the list to a window, in either form: <TimeInput v-model="t" min="6:00 am" max="22:00" :step="30" clearable />
 */
import { computed } from 'vue'
import SelectInput from './SelectInput.vue'
import { TIMES } from '@/lib/dates'
const props = defineProps({
  value: String, placeholder: { type: String, default: 'Select time...' }, size: String, width: String,
  step: { type: Number, default: 15 }, min: String, max: String, disabled: Boolean, clearable: Boolean,
})
const model = defineModel({ type: String })
const minutes = (t) => {
  const m = String(t || '').trim().match(/^(\d{1,2}):(\d{2})\s*(am|pm)?$/i)
  if (!m) return null
  let h = +m[1] % (m[3] ? 12 : 24)
  if (m[3]?.toLowerCase() === 'pm') h += 12
  return h * 60 + +m[2]
}
const options = computed(() => {
  const lo = minutes(props.min), hi = minutes(props.max)
  return TIMES.filter((_, i) => (i * 15) % props.step === 0 && (lo == null || i * 15 >= lo) && (hi == null || i * 15 <= hi))
})
</script>
<template>
  <SelectInput v-model="model" :value="value" :options="options" :placeholder="placeholder" icon="clock" :size="size" :width="width" :disabled="disabled" :clearable="clearable" search-placeholder="Type a time, e.g. 7:30" />
</template>
