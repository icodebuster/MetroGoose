<script setup>
/**
 * Full-width notice for the whole app or a whole page: maintenance, offline, a trial ending, an archived record.
 * <Banner tone="warning" title="You are offline" dismissible>Changes are sent when you reconnect.
 *   <template #actions><Btn size="sm">Try again</Btn></template></Banner>
 * Put it above the page, under the top bar, edge to edge: it has no rounded corners and several stack cleanly.
 * For a message inside the content, about one card or one form, use Alert.
 * tone: info (default) | warning | danger | success | neutral | brand.
 * icon: an icon name, or false for none. The default is the tone's own icon.
 * open: show and hide it from the parent (:open="offline"); it slides open and shut.
 * dismissible: an x that hides it and emits `dismiss`.
 * storage-key: remembers the dismissal in this browser (localStorage) until `version` changes, so the next
 * announcement shows again. Without a storage-key a dismissed banner is back when `open` next turns true, or on reload.
 * sticky: pins it to the top of its scroll container. compact: a single line; text that does not fit is cut.
 * It is announced politely (role status); warning and danger interrupt (role alert).
 * Slots: default (the text), #actions (a button or link).
 */
defineOptions({ inheritAttrs: false })
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  tone: { type: String, default: 'info' },
  icon: { type: [String, Boolean], default: true },
  title: String,
  open: { type: Boolean, default: true },
  dismissible: Boolean,
  storageKey: String,
  version: { type: [String, Number], default: 1 },
  sticky: Boolean,
  compact: Boolean,
})
const emit = defineEmits(['dismiss'])

const T = {
  info: 'border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/15 dark:text-blue-300',
  warning: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-500/30 dark:bg-amber-500/15 dark:text-amber-300',
  danger: 'border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/15 dark:text-red-300',
  success: 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/15 dark:text-emerald-300',
  neutral: 'border-line bg-surface-2 text-ink-2',
  brand: 'border-brand-200 bg-brand-50 text-brand-700',
}
const ICON = { info: 'info', warning: 'alert-triangle', danger: 'alert-circle', success: 'check-circle', neutral: 'info', brand: 'megaphone' }
const ic = computed(() => (props.icon === false ? null : typeof props.icon === 'string' && props.icon ? props.icon : ICON[props.tone] || ICON.info))
const role = computed(() => (props.tone === 'warning' || props.tone === 'danger' ? 'alert' : 'status'))

// A dismissal is stored as the version that was dismissed, so raising `version` brings the banner back for everyone.
const key = () => `metrogoose.banner.${props.storageKey}`
function remembered() {
  if (!props.storageKey) return false
  try { return localStorage.getItem(key()) === String(props.version) } catch { return false }
}
const dismissed = ref(remembered())
watch(() => [props.storageKey, props.version], () => { dismissed.value = remembered() })
watch(() => props.open, (v) => { if (v) dismissed.value = remembered() })
const shown = computed(() => props.open && !dismissed.value)
function dismiss() {
  dismissed.value = true
  if (props.storageKey) { try { localStorage.setItem(key(), String(props.version)) } catch { /* storage blocked: dismissed for this visit only */ } }
  emit('dismiss')
}
</script>
<template>
  <!-- The row height animates between 0fr and 1fr, so the page below slides instead of jumping. -->
  <Transition enter-from-class="!grid-rows-[0fr] opacity-0" enter-active-class="transition-[grid-template-rows,opacity] duration-200 ease-out motion-reduce:transition-none"
    leave-to-class="!grid-rows-[0fr] opacity-0" leave-active-class="transition-[grid-template-rows,opacity] duration-150 ease-in motion-reduce:transition-none">
    <div v-if="shown" v-bind="$attrs" :role="role" :data-tone="tone" :class="['@container grid min-w-0 grid-rows-[1fr] bg-surface', sticky && 'sticky top-0 z-[5]']">
      <div class="min-h-0 overflow-hidden">
        <div :class="['flex gap-x-3 gap-y-2 border-b px-4', compact ? 'items-center py-1.5 text-[12.5px] leading-[18px]' : 'flex-wrap items-start py-2.5 text-[13.5px] leading-5', T[tone] || T.info]">
          <Icon v-if="ic" :name="ic" :class="compact ? '!size-4' : 'mt-px'" />
          <div :class="['min-w-0 flex-1 basis-0', compact && 'truncate']">
            <strong v-if="title" :class="['font-semibold', $slots.default && 'mr-1.5', tone === 'neutral' && 'text-ink']">{{ title }}</strong>
            <span v-if="$slots.default" class="text-ink-2"><slot /></span>
          </div>
          <!-- Narrow: the actions drop to a second line under the text and the x stays on the first. Wide: one line, x last. -->
          <div v-if="$slots.actions" :class="['flex items-center gap-2', compact ? '-my-1 shrink-0' : ['order-last max-w-full basis-full flex-wrap @xl:order-none @xl:-my-1.5 @xl:basis-auto @xl:self-center', ic && 'pl-[30px] @xl:pl-0']]"><slot name="actions" /></div>
          <button v-if="dismissible" type="button" aria-label="Dismiss" title="Dismiss" @click="dismiss"
            :class="['-mr-1.5 grid shrink-0 place-items-center rounded-md opacity-70 hover:bg-black/5 hover:opacity-100 focus-visible:opacity-100 focus-visible:focus-ring dark:hover:bg-white/10 [&_svg]:size-4', compact ? '-my-1 size-6' : '-my-0.5 size-6']">
            <Icon name="x" />
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>
