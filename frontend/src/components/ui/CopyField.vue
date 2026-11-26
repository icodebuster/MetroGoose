<script setup>
/**
 * Read-only value with a copy button: share links, API keys, record numbers, webhook URLs.
 * <CopyField value="https://example.com/q/Q20057.01_01" label="Client link" />
 * <CopyField :value="apiKey" mono masked aria-label="API key" />
 * label: short prefix shown inside the field (the field label itself still belongs in <Field>). icon: leading icon.
 * mono: monospace, for codes and keys. masked: dots with a show / hide toggle; copying always copies the real value.
 * size: md (default) | sm. width: any CSS width. compact: icon-only copy button. toast: message on success (default none).
 * A long value scrolls inside the field and is selected on focus. Emits `copied` with the text.
 * aria-label and id go to the input; class and style to the field.
 */
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { useCopy } from './useCopy'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  value: { type: [String, Number], default: '' }, label: String, icon: String, mono: Boolean, masked: Boolean,
  size: String, width: String, compact: Boolean, toast: String, disabled: Boolean,
})
const emit = defineEmits(['copied'])
const { copied, copy } = useCopy()
const reveal = ref(false)
const text = computed(() => String(props.value ?? ''))
const shown = computed(() => (props.masked && !reveal.value ? '•'.repeat(Math.min(Math.max(text.value.length, 8), 28)) : text.value))
const off = computed(() => props.disabled || !text.value)
async function run() { if (!off.value && (await copy(text.value, props.toast))) emit('copied', text.value) }
const rest = ({ class: _c, style: _s, ...a }) => a
const BTN = 'grid shrink-0 place-items-center rounded-md text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:pointer-events-none disabled:opacity-50 [&_svg]:!text-current'
</script>
<template>
  <div :class="[INPUT_SHELL, shellSize(size), 'relative !bg-surface-2 !pr-1 !shadow-none border-line-strong', $attrs.class]" :style="[width && { width }, $attrs.style]">
    <span v-if="label" :class="['flex shrink-0 items-center self-stretch whitespace-nowrap rounded-l-lg border-r border-line bg-surface-3 text-[13px] font-medium text-ink-3', size === 'sm' ? '-ml-2.5 px-2.5' : '-ml-3 px-3']">{{ label }}</span>
    <Icon v-if="icon" :name="icon" />
    <input readonly v-bind="rest($attrs)" :value="shown" :aria-label="$attrs['aria-label'] || label || 'Value to copy'" spellcheck="false"
      :class="['min-w-0 flex-1 bg-transparent text-ink-2 outline-none', mono && 'font-mono text-[12.5px]', masked && !reveal && 'tracking-[0.12em]']" @focus="$event.target.select()" />
    <button v-if="masked" type="button" :aria-label="reveal ? 'Hide value' : 'Show value'" :title="reveal ? 'Hide' : 'Show'" :aria-pressed="reveal" @click="reveal = !reveal"
      :class="[BTN, size === 'sm' ? 'size-6' : 'size-7']"><Icon :name="reveal ? 'eye-off' : 'eye'" /></button>
    <button type="button" :disabled="off" :aria-label="copied ? 'Copied' : 'Copy'" :title="compact ? (copied ? 'Copied' : 'Copy') : undefined" @click="run"
      :class="[BTN, 'grid-flow-col gap-1.5 text-[12.5px] font-semibold', size === 'sm' ? 'h-6' : 'h-7', compact ? (size === 'sm' ? 'w-6' : 'w-7') : 'px-2', copied && '!text-emerald-700 dark:!text-emerald-300']">
      <Icon :name="copied ? 'check' : 'copy'" /><span v-if="!compact">{{ copied ? 'Copied' : 'Copy' }}</span>
    </button>
    <span class="sr-only" role="status">{{ copied ? 'Copied' : '' }}</span>
  </div>
</template>
