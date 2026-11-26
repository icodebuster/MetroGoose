<script setup>
/** Shows the toasts raised with toast() from lib/ui.js. Mounted once in App.vue. */
import { toasts, dismissToast } from '@/lib/ui'
const K = { success: ['check-circle', 'text-brand-300'], error: ['alert-circle', 'text-red-400'], info: ['info', 'text-blue-300'], warning: ['alert-triangle', 'text-amber-300'] }
</script>
<template>
  <div class="pointer-events-none fixed bottom-5 left-1/2 z-[90] flex w-max max-w-[calc(100vw-32px)] -translate-x-1/2 flex-col items-center gap-2">
    <TransitionGroup enter-from-class="translate-y-3 opacity-0" enter-active-class="transition duration-200" leave-to-class="opacity-0" leave-active-class="transition duration-150">
      <div v-for="t in toasts" :key="t.id" class="pointer-events-auto flex max-w-[520px] items-center gap-2.5 rounded-xl bg-nav px-4 py-2.5 text-[13.5px] text-nav-strong shadow-xl dark:bg-surface-3 dark:ring-1 dark:ring-white/10 [&_svg]:size-[18px]">
        <Icon :name="K[t.kind]?.[0] || 'info'" :class="K[t.kind]?.[1] || ''" />
        <span class="min-w-0">{{ t.message }}</span>
        <button v-if="t.action" type="button" class="ml-1 shrink-0 font-semibold text-brand-300 hover:underline" @click="t.action(); dismissToast(t.id)">{{ t.actionLabel || 'Undo' }}</button>
        <button type="button" class="ml-1 grid size-6 shrink-0 place-items-center rounded-md text-nav-text hover:bg-white/10 hover:text-white [&_svg]:size-3.5" @click="dismissToast(t.id)"><Icon name="x" /></button>
      </div>
    </TransitionGroup>
  </div>
</template>
