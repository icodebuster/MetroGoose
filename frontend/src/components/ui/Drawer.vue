<script setup>
/** Right-hand panel. Use inside <Overlay side="right">. Same props/slots as <Modal>. */
import Modal from './Modal.vue'
defineProps({ title: String, sub: String, icon: String, tone: String, size: String, closeTo: String })
defineEmits(['close'])
</script>
<template>
  <Modal drawer :title="title" :sub="sub" :icon="icon" :tone="tone" :size="size" :close-to="closeTo" @close="$emit('close')">
    <template v-if="$slots.title" #title><slot name="title" /></template>
    <template v-if="$slots.sub" #sub><slot name="sub" /></template>
    <template v-if="$slots['header-actions']" #header-actions><slot name="header-actions" /></template>
    <slot />
    <template v-if="$slots.footer" #footer><slot name="footer" /></template>
  </Modal>
</template>
