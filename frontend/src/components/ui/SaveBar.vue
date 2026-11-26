<script setup>
/**
 * Unsaved-changes bar for a settings page or an inline editor: says where the form stands and holds Save and Discard.
 * <SaveBar :dirty="dirty" :saving="saving" saved-text="Saved 2 min ago" @save="save" @discard="reset" />
 * States, in this order: error (a message, Save becomes "Try again") > saving > dirty ("Unsaved changes") > clean (saved-text, or hint).
 * message: the dirty text (default "Unsaved changes"). count: number of changes, shown as "3 unsaved changes".
 * hint: what saving does, shown while clean and nothing has been saved yet. primary: the save label (default "Save changes").
 * discard: its label, or false to hide it. disabled: the form is not valid yet, so Save stays off even when dirty.
 * sticky: floats at the bottom of its scroll container, raised. shortcut: Cmd / Ctrl + S saves while dirty.
 * Slots: default (extra text or controls after the message), #actions (buttons before Discard). Emits `save` and `discard`.
 */
import { computed, onBeforeUnmount, onMounted } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import Spinner from './Spinner.vue'
const props = defineProps({
  dirty: Boolean, saving: Boolean, error: String, savedText: String, hint: String, message: { type: String, default: 'Unsaved changes' }, count: Number,
  primary: { type: String, default: 'Save changes' }, discard: { type: [String, Boolean], default: 'Discard' }, disabled: Boolean, sticky: Boolean, shortcut: Boolean,
})
const emit = defineEmits(['save', 'discard'])
const state = computed(() => (props.error ? 'error' : props.saving ? 'saving' : props.dirty ? 'dirty' : 'clean'))
const dirtyText = computed(() => (props.count ? `${props.count} unsaved change${props.count === 1 ? '' : 's'}` : props.message))
const canSave = computed(() => props.dirty && !props.saving && !props.disabled)
const KEY = 'mod+s' // Btn prints it as the platform writes it: the Command sign and S on a Mac, Ctrl+S elsewhere
function onKey(e) {
  if (!props.shortcut || e.key.toLowerCase() !== 's' || !(e.metaKey || e.ctrlKey)) return
  e.preventDefault()
  if (canSave.value) emit('save')
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>
<template>
  <div :class="['flex min-w-0 flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border px-4 py-3 text-[13px] transition-colors',
    sticky ? 'sticky bottom-3 z-[5] bg-surface/95 shadow-lg backdrop-blur' : 'bg-surface shadow-xs',
    state === 'error' ? 'border-red-200 dark:border-red-500/40' : state === 'dirty' ? 'border-amber-200 dark:border-amber-500/40' : 'border-line']">
    <div class="flex min-w-0 flex-1 basis-[200px] items-center gap-2" role="status" aria-live="polite">
      <template v-if="state === 'error'">
        <Icon name="alert-circle" class="!size-4 text-red-600 dark:text-red-400" /><span class="min-w-0 font-semibold text-red-700 dark:text-red-300">{{ error }}</span>
      </template>
      <template v-else-if="state === 'saving'"><Spinner size="sm" /><span class="font-medium text-ink-2">Saving...</span></template>
      <template v-else-if="state === 'dirty'">
        <i class="size-2 shrink-0 rounded-full bg-amber-500" /><span class="min-w-0 font-semibold text-ink">{{ dirtyText }}</span>
      </template>
      <template v-else-if="savedText">
        <Icon name="check-circle" class="!size-4 text-emerald-600 dark:text-emerald-400" /><span class="min-w-0 text-ink-3">{{ savedText }}</span>
      </template>
      <span v-else class="min-w-0 text-ink-3">{{ hint || 'No unsaved changes' }}</span>
      <slot />
    </div>
    <div class="flex shrink-0 flex-wrap items-center gap-2">
      <slot name="actions" />
      <Btn v-if="discard && (dirty || error) && !saving" variant="ghost" @click="emit('discard')">{{ discard === true ? 'Discard' : discard }}</Btn>
      <Btn variant="primary" :loading="saving" :disabled="!canSave" :kbd="shortcut && canSave ? KEY : undefined" @click="emit('save')">{{ error ? 'Try again' : primary }}</Btn>
    </div>
  </div>
</template>
