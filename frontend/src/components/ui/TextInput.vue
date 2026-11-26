<script setup>
/**
 * <TextInput v-model="abn" placeholder="e.g. 84 612 447 903" icon="search" prefix="$" suffix="hrs" suffix-box="Check" numeric />
 * Pass `value` instead of v-model for static display.
 */
import { ref, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
const props = defineProps({ value: [String, Number], placeholder: String, icon: String, prefix: String, suffix: String, prefixBox: String, suffixBox: String,
  numeric: Boolean, disabled: Boolean, readonly: Boolean, size: String, type: { type: String, default: 'text' }, error: Boolean, width: String })
const model = defineModel({ type: [String, Number] })
const local = ref(model.value ?? props.value ?? '')
watch(() => props.value, (v) => (local.value = v ?? ''))
watch(local, (v) => (model.value = v))
watch(model, (v) => { if ((v ?? '') !== local.value) local.value = v ?? '' })
</script>
<template>
  <div :class="[INPUT_SHELL, shellSize(size), error ? 'border-red-300 dark:border-red-500/40' : 'border-line-strong', (disabled || readonly) && '!bg-surface-2 text-ink-3 !shadow-none']" :style="width && { width }">
    <span v-if="prefixBox" class="-ml-3 self-stretch flex items-center rounded-l-lg border-r border-line bg-surface-2 px-3 text-[13.5px] text-ink-3">{{ prefixBox }}</span>
    <Icon v-if="icon" :name="icon" />
    <span v-if="prefix" class="text-[13.5px] text-ink-3">{{ prefix }}</span>
    <input v-model="local" :type="type" :placeholder="placeholder" :disabled="disabled" :readonly="readonly"
      :class="['min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4', numeric && 'num text-right']" />
    <span v-if="suffix" class="text-[13.5px] text-ink-3">{{ suffix }}</span>
    <slot name="suffix" />
    <span v-if="suffixBox" class="-mr-3 self-stretch flex items-center rounded-r-lg border-l border-line bg-surface-2 px-3 text-[13.5px] text-ink-3">{{ suffixBox }}</span>
  </div>
</template>
