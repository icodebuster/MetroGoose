<script setup>
/** Floating save bar for forms. Emits `submit` from the primary button and `cancel` (or navigates to cancel-to).
 * <FormActions primary="Create lead" cancel-to="/pipeline" @submit="f.submit(save)" />
 * sticks to the bottom of the viewport and lines up with FormSection's width. <FormActions primary="Create company" cancel-to="/companies" hint="..."><template #left>...</template></FormActions> */
import { getCurrentInstance } from 'vue'
import Btn from './Btn.vue'
defineEmits(['submit', 'cancel'])
const inst = getCurrentInstance()
const hasCancel = () => !!inst?.vnode?.props?.onCancel
const back = () => window.history.back()
defineProps({ primary: { type: String, default: 'Save changes' }, secondary: { type: [String, Boolean], default: 'Cancel' }, cancelTo: String, danger: Boolean, hint: String, primaryIcon: String })
</script>
<template>
  <div class="sticky bottom-4 z-[5] mt-6 flex max-w-[1192px] items-center justify-end gap-2 rounded-xl border border-line bg-surface/95 px-4 py-3 shadow-lg backdrop-blur">
    <slot name="left" />
    <span v-if="hint" class="text-[13px] text-ink-3">{{ hint }}</span>
    <span class="flex-1" />
    <Btn v-if="secondary" variant="ghost" :to="cancelTo" @click="!cancelTo && (hasCancel() ? $emit('cancel') : back())">{{ secondary }}</Btn>
    <slot name="extra" />
    <Btn :variant="danger ? 'danger-solid' : 'primary'" :icon="primaryIcon" @click="$emit('submit')">{{ primary }}</Btn>
  </div>
</template>
