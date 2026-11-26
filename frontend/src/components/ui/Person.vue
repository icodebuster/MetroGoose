<script setup>
/** Name with avatar and optional sub-line. <Person name="Morgan Lee" sub="Sales" to="/contacts/1" /> */
import Avatar from './Avatar.vue'
defineProps({ name: { type: String, required: true }, sub: String, to: String, size: { type: String, default: 'sm' }, avatar: { type: Boolean, default: true }, square: Boolean })
</script>
<template>
  <div class="flex min-w-0 items-center gap-2.5">
    <Avatar v-if="avatar" :name="name" :size="size" :square="square" />
    <div class="min-w-0">
      <RouterLink v-if="to" :to="to" class="block truncate font-semibold text-ink hover:underline">{{ name }}</RouterLink>
      <div v-else class="truncate font-semibold text-ink">{{ name }}</div>
      <div v-if="sub || $slots.sub" class="truncate text-[12.5px] text-ink-3"><slot name="sub">{{ sub }}</slot></div>
    </div>
  </div>
</template>
