<script setup>
/**
 * Confirm dialog for an action that cannot be undone: the confirm button stays locked until a phrase is typed.
 * <TypedConfirm v-model:open="open" phrase="Acme Motors" title="Delete Acme Motors?"
 *   confirm-label="Delete company" :consequences="['14 contacts', '6 quotes']" :confirm="removeCompany"
 *   @confirm="toast('Company deleted')">This cannot be undone.</TypedConfirm>
 * phrase: what has to be typed, usually the record's name, or a word such as DELETE. Spaces at either end
 * are ignored, and so is upper and lower case unless case-sensitive is set. Pasting is allowed, and a click
 * on the phrase selects it for copying.
 * consequences: a short list of what will be lost, in a red box headed by consequences-title.
 * confirm: an optional async function. While it runs the dialog is busy and cannot be closed. When it
 * resolves, the dialog emits `confirm` and closes. When it rejects, the dialog stays open and shows the
 * error's message. Without it, `confirm` is emitted straight away.
 * Emits `cancel` on Cancel, Esc or a click outside. Enter in the field confirms once the phrase matches.
 * Slot: default (the body under the title).
 * It is a modal dialog teleported to body: focus starts in the field, stays inside, and returns to what opened it.
 * For a question that can be undone, or that needs no typing, use confirm() from lib/ui.
 */
defineOptions({ inheritAttrs: false })
import { computed, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
const props = defineProps({
  phrase: { type: String, required: true },
  title: { type: String, default: 'Are you sure?' },
  consequences: { type: Array, default: () => [] },
  consequencesTitle: { type: String, default: 'You will lose' },
  confirmLabel: { type: String, default: 'Delete' },
  cancelLabel: { type: String, default: 'Cancel' },
  caseSensitive: Boolean,
  confirm: Function,
})
const open = defineModel('open', { type: Boolean, default: false })
const emit = defineEmits(['confirm', 'cancel'])
const uid = 'tc-' + useId()
const panel = ref(null), input = ref(null)
const typed = ref(''), busy = ref(false), error = ref('')

const norm = (s) => { const t = String(s ?? '').trim().replace(/\s+/g, ' '); return props.caseSensitive ? t : t.toLowerCase() }
const matches = computed(() => !!norm(props.phrase) && norm(typed.value) === norm(props.phrase))

async function go() {
  if (!matches.value || busy.value) return
  error.value = ''
  if (props.confirm) {
    busy.value = true
    // The field turns read-only and the buttons switch off: park focus on the panel so the keyboard stays inside the dialog.
    panel.value?.focus({ preventScroll: true })
    try { await props.confirm() } catch (e) {
      busy.value = false
      error.value = (e && e.message) || (typeof e === 'string' && e) || 'That did not work. Nothing was changed.'
      nextTick(() => input.value?.focus({ preventScroll: true }))
      return
    }
    busy.value = false
  }
  emit('confirm')
  open.value = false
}
function cancel() {
  if (busy.value) return
  emit('cancel')
  open.value = false
}
function onKey(e) {
  e.stopPropagation() // modal: shortcuts of the page behind must not fire while this is open
  if (e.isComposing) return
  if (e.key === 'Escape') { e.preventDefault(); cancel() }
  else if (e.key === 'Enter' && e.target === input.value) { e.preventDefault(); go() }
  else if (e.key === 'Tab') {
    // Focus trap: Tab cycles through what can take focus inside the panel.
    const els = [...panel.value.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])')]
    e.preventDefault()
    if (!els.length) return
    const i = els.indexOf(document.activeElement)
    const next = e.shiftKey ? els[i <= 0 ? els.length - 1 : i - 1] : els[i < 0 || i === els.length - 1 ? 0 : i + 1]
    next.focus()
  }
}

// Open: remember what had focus, stop the page scrolling (keeping the width the scrollbar took), focus the field. Close: undo it all.
let opener = null, shell = null, restore = null
function lock() {
  const root = document.documentElement, was = { overflow: root.style.overflow, paddingRight: root.style.paddingRight }
  const before = root.clientWidth
  root.style.overflow = 'hidden'
  const gap = root.clientWidth - before
  if (gap > 0) root.style.paddingRight = `${gap}px`
  restore = () => { root.style.overflow = was.overflow; root.style.paddingRight = was.paddingRight; restore = null }
}
watch(open, (v) => {
  if (v) {
    opener = document.activeElement
    shell = panel.value?.parentElement || null // still in the DOM while the close transition runs, unlike the ref
    typed.value = ''; error.value = ''; busy.value = false
    lock()
    nextTick(() => input.value?.focus({ preventScroll: true }))
  } else {
    restore?.()
    const back = opener, box = shell
    opener = shell = null
    // One macrotask later, so the Enter or Esc that closed the dialog cannot land on the opener too. Focus goes back unless something else took it.
    setTimeout(() => { const a = document.activeElement; if (back?.isConnected && (!a || a === document.body || box?.contains(a))) back.focus?.({ preventScroll: true }) })
  }
}, { immediate: true, flush: 'post' })
onBeforeUnmount(() => restore?.())
</script>
<template>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-150 motion-reduce:transition-none" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-100 motion-reduce:transition-none">
      <div v-if="open" class="fixed inset-0 z-[85] flex items-start justify-center overflow-y-auto bg-[rgba(16,24,40,.48)] px-6 pb-6 pt-[14vh] dark:bg-black/60 max-sm:px-3 max-sm:pt-10" @mousedown.self="cancel" @keydown="onKey">
        <div ref="panel" v-bind="$attrs" role="alertdialog" aria-modal="true" :aria-labelledby="`${uid}-title`" :aria-describedby="$slots.default ? `${uid}-body` : undefined" :aria-busy="busy || undefined" tabindex="-1"
          class="w-full max-w-[440px] rounded-2xl bg-surface shadow-xl outline-none dark:ring-1 dark:ring-line">
          <div class="flex items-start gap-3.5 px-6 pt-5 max-sm:px-4">
            <div class="grid size-11 shrink-0 place-items-center rounded-xl border border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/15 dark:text-red-300 [&_svg]:size-5"><Icon name="alert-triangle" /></div>
            <div class="min-w-0 flex-1">
              <h2 :id="`${uid}-title`" class="text-lg font-semibold leading-[26px] tracking-[-0.01em] text-ink [overflow-wrap:anywhere]">{{ title }}</h2>
              <div v-if="$slots.default" :id="`${uid}-body`" class="mt-1 text-[13.5px] text-ink-3"><slot /></div>
            </div>
          </div>
          <div class="px-6 pt-4 max-sm:px-4">
            <div v-if="consequences.length" class="mb-4 rounded-[10px] border border-red-200 bg-red-50 px-3.5 py-3 dark:border-red-500/30 dark:bg-red-500/10">
              <div class="text-[12.5px] font-semibold text-red-700 dark:text-red-300">{{ consequencesTitle }}</div>
              <ul class="mt-1.5 flex flex-col gap-1 text-[13px] text-ink-2">
                <li v-for="(c, i) in consequences" :key="i" class="flex items-start gap-2">
                  <Icon name="x" class="mt-[3px] !size-3.5 text-red-600 dark:text-red-400" /><span class="min-w-0 [overflow-wrap:anywhere]">{{ c }}</span>
                </li>
              </ul>
            </div>
            <label :for="`${uid}-input`" class="mb-1.5 block text-[13px] text-ink-2">Type <b class="select-all font-semibold text-ink [overflow-wrap:anywhere]">{{ phrase }}</b> to confirm</label>
            <div class="relative">
              <input :id="`${uid}-input`" ref="input" v-model="typed" type="text" :readonly="busy" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false"
                :aria-describedby="error ? `${uid}-error` : undefined" :data-match="matches || undefined"
                class="h-[38px] w-full rounded-lg border border-line-strong bg-surface pl-3 pr-9 text-sm text-ink shadow-xs outline-none read-only:bg-surface-2 read-only:text-ink-3 focus:border-brand-500 focus:focus-ring" />
              <Icon v-if="matches" name="check" class="pointer-events-none absolute right-3 top-1/2 !size-4 -translate-y-1/2 text-emerald-600 dark:text-emerald-400" />
              <span class="sr-only" aria-live="polite">{{ matches ? `The phrase matches. ${confirmLabel} is now available.` : '' }}</span>
            </div>
            <p v-if="error" :id="`${uid}-error`" role="alert" class="mt-2 flex items-start gap-1.5 text-[13px] text-red-700 dark:text-red-300 [&_svg]:mt-0.5 [&_svg]:size-3.5">
              <Icon name="alert-circle" /><span class="min-w-0 [overflow-wrap:anywhere]">{{ error }}</span>
            </p>
          </div>
          <div class="flex flex-wrap justify-end gap-2 px-6 py-4 max-sm:px-4">
            <Btn variant="ghost" data-typed-cancel :disabled="busy" @click="cancel">{{ cancelLabel }}</Btn>
            <Btn variant="danger-solid" data-typed-confirm :disabled="!matches" :loading="busy" @click="go">{{ confirmLabel }}</Btn>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
