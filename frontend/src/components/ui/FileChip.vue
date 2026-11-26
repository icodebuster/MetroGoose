<script setup>
/**
 * One file: type tile, name, a meta line and actions. For email attachments, uploads in a form and file lists.
 * <FileChip name="Dock B access passes.pdf" meta="212 KB · saved to Site plans" />
 * <FileChip name="Stand A12 render.png" meta="2.4 MB" removable @remove="drop(f)"><Btn size="sm" variant="ghost" icon="download" title="Download" /></FileChip>
 * href (opens in a new tab) or to (a route) turns the name into a link. type overrides the tile when the name has no useful extension.
 * progress: 0 to 100 while uploading (a bar replaces the meta line). loading: a spinner, for a file being scanned or generated.
 * error: a message in red instead of the meta line (upload failed). removable: an x that emits `remove`.
 * block: full width, for a stacked list; otherwise it is as wide as its content and truncates the name when out of room.
 * Slots: default (actions on the right), #meta (rich meta line), #icon (replace the tile).
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import FileIcon from './FileIcon.vue'
import ProgressBar from './ProgressBar.vue'
import Spinner from './Spinner.vue'
const props = defineProps({
  name: { type: String, required: true }, meta: String, type: String, href: String, to: String,
  progress: Number, loading: Boolean, error: String, removable: Boolean, block: Boolean,
})
defineEmits(['remove'])
const uploading = computed(() => props.progress != null && props.progress < 100 && !props.error)
const link = computed(() => (props.to ? { to: props.to } : props.href ? { href: props.href, target: '_blank', rel: 'noopener' } : null))
</script>
<template>
  <div :class="['min-w-0 max-w-full items-center gap-2.5 rounded-[10px] border bg-surface py-2 pl-2 pr-2.5 text-[13px]', block ? 'flex w-full' : 'inline-flex align-middle',
    error ? 'border-red-200 dark:border-red-500/40' : 'border-line']">
    <slot name="icon"><FileIcon :name="name" :type="type" /></slot>
    <div class="min-w-0 flex-1">
      <component :is="to ? 'RouterLink' : href ? 'a' : 'div'" v-bind="link" :title="name"
        :class="['block truncate font-semibold leading-[18px] text-ink', link && 'rounded hover:text-brand-700 hover:underline focus-visible:focus-ring']">{{ name }}</component>
      <div v-if="error" class="flex items-center gap-1 truncate text-xs text-red-700 dark:text-red-300 [&_svg]:size-3"><Icon name="alert-circle" /><span class="truncate">{{ error }}</span></div>
      <div v-else-if="uploading" class="mt-1 flex items-center gap-2">
        <ProgressBar :value="progress" size="sm" class="w-28 max-w-full" /><span class="num shrink-0 text-xs text-ink-3">{{ Math.round(progress) }}%</span>
      </div>
      <div v-else-if="meta || $slots.meta" class="truncate text-xs leading-4 text-ink-3"><slot name="meta">{{ meta }}</slot></div>
    </div>
    <Spinner v-if="loading" size="sm" class="shrink-0" />
    <div v-if="$slots.default" class="flex shrink-0 items-center gap-0.5"><slot /></div>
    <button v-if="removable" type="button" :aria-label="`Remove ${name}`" title="Remove" @click="$emit('remove')"
      class="-mr-1 grid size-7 shrink-0 place-items-center rounded-md text-ink-4 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring [&_svg]:size-3.5"><Icon name="x" /></button>
  </div>
</template>
