<script setup>
/** Renders the confirm / prompt dialog opened by lib/ui.js. */
import { ref, watch, nextTick } from 'vue'
import { dialog, settleDialog } from '@/lib/ui'
const input = ref(null)
const val = ref('')
watch(() => dialog.open, async (o) => { if (o) { val.value = dialog.value || ''; await nextTick(); input.value?.focus(); input.value?.select() } })
const ok = () => settleDialog(dialog.kind === 'prompt' ? val.value.trim() || null : true)
</script>
<template>
  <Transition enter-from-class="opacity-0" enter-active-class="transition duration-150" leave-to-class="opacity-0" leave-active-class="transition duration-100">
    <div v-if="dialog.open" class="fixed inset-0 z-[85] flex items-start justify-center bg-black/50 px-6 pt-[18vh] dark:bg-black/60" @click.self="settleDialog(dialog.kind === 'prompt' ? null : false)" @keydown.esc="settleDialog(dialog.kind === 'prompt' ? null : false)">
      <div class="w-full max-w-[440px] rounded-2xl bg-surface shadow-xl dark:ring-1 dark:ring-line" role="dialog" aria-modal="true">
        <div class="flex items-start gap-3.5 px-6 pt-5">
          <div :class="['grid size-11 shrink-0 place-items-center rounded-xl border [&_svg]:size-5', dialog.danger ? 'border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/15 dark:text-red-300' : 'border-brand-100 bg-brand-50 text-brand-600']"><Icon :name="dialog.danger ? 'alert-triangle' : dialog.kind === 'prompt' ? 'edit' : 'help'" /></div>
          <div class="min-w-0 flex-1">
            <h2 class="text-lg font-semibold leading-[26px] tracking-[-0.01em]">{{ dialog.title }}</h2>
            <p v-if="dialog.body" class="mt-1 text-[13.5px] text-ink-3">{{ dialog.body }}</p>
          </div>
        </div>
        <div v-if="dialog.kind === 'prompt'" class="px-6 pt-4">
          <label class="mb-1.5 block text-[13px] font-semibold text-ink-2">{{ dialog.label || 'Name' }}</label>
          <input ref="input" v-model="val" :placeholder="dialog.placeholder" class="h-[38px] w-full rounded-lg border border-line-strong bg-surface px-3 text-sm text-ink shadow-xs outline-none focus:border-brand-500 focus:focus-ring" @keydown.enter="ok" />
        </div>
        <div class="flex justify-end gap-2 px-6 py-4">
          <Btn variant="ghost" data-dialog-cancel @click="settleDialog(dialog.kind === 'prompt' ? null : false)">{{ dialog.cancelLabel }}</Btn>
          <Btn :variant="dialog.danger ? 'danger-solid' : 'primary'" @click="ok">{{ dialog.confirmLabel }}</Btn>
        </div>
      </div>
    </div>
  </Transition>
</template>
