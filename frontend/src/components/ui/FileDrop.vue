<script setup>
/**
 * Drag-and-drop upload zone; click (or Enter / Space) to browse. v-model is an array of { name, size, type }.
 * <FileDrop v-model="plans" accept=".pdf,.dwg,.png" multiple :max-size="20" :max-files="5" @reject="(list) => ..." />
 * accept: extensions and / or MIME types (image/*). max-size is in MB. Rejected files (type, size, count, already added)
 * show inline under the zone and emit `reject` with [{ name, reason }]. Without `multiple` a new file replaces the old one.
 * compact: a single-row zone for tight forms. title / hint replace the default copy. error: red border.
 * Each entry also carries `file`, the browser File, for the page to send. manual: the page does the upload itself, so the zone
 * shows no progress animation of its own (MetroGoose addition; the source kit only recorded names).
 */
import { computed, onBeforeUnmount, reactive, ref, useId } from 'vue'
import Icon from './Icon.vue'
import Btn from './Btn.vue'
import { tone } from '@/lib/tones'
const props = defineProps({
  accept: String, multiple: Boolean, maxSize: Number, maxFiles: Number, compact: Boolean,
  title: String, hint: String, disabled: Boolean, error: Boolean, manual: Boolean,
})
const model = defineModel({ type: Array, default: () => [] })
const emit = defineEmits(['reject'])
const uid = useId()
const input = ref(null)
const over = ref(false)
const rejected = ref([])

const keyOf = (f) => `${f.name}:${f.size}`
const progress = reactive({}) // key -> 0..100, only for files added since this field mounted
const files = computed(() => (model.value || []).map((f) => ({ ...f, key: keyOf(f), pct: progress[keyOf(f)] ?? 100 })))

const acceptList = computed(() => (props.accept || '').split(',').map((s) => s.trim().toLowerCase()).filter(Boolean))
function accepts(f) {
  if (!acceptList.value.length) return true
  const name = f.name.toLowerCase(), type = (f.type || '').toLowerCase()
  return acceptList.value.some((a) => (a.startsWith('.') ? name.endsWith(a) : a.endsWith('/*') ? type.startsWith(a.slice(0, -1)) : type === a))
}
const list = (xs) => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} or ${xs[xs.length - 1]}` : xs[0] || '')
const acceptLabel = computed(() => list(acceptList.value.map((a) => (a.startsWith('.') ? a.slice(1).toUpperCase() : a.endsWith('/*') ? a.split('/')[0] + 's' : (a.split('/')[1] || a).toUpperCase()))))
const hintText = computed(() => props.hint ?? [acceptLabel.value, props.maxSize && `up to ${props.maxSize} MB${props.multiple ? ' each' : ''}`, props.multiple && props.maxFiles && `${props.maxFiles} files max`].filter(Boolean).join(', '))

function fmtSize(b) {
  if (b < 1024) return `${b} B`
  if (b < 1024 * 1024) return `${Math.round(b / 1024)} KB`
  return `${(b / 1024 / 1024).toFixed(b < 10 * 1024 * 1024 ? 1 : 0)} MB`
}
const KINDS = [
  { re: /\.pdf$/i, icon: 'quote', cls: tone('red').soft },
  { re: /\.(dwg|dxf|skp|step|stp)$/i, icon: 'ruler', cls: tone('blue').soft },
  { re: /\.(png|jpe?g|gif|webp|svg|heic|tiff?)$/i, icon: 'image', cls: tone('violet').soft },
  { re: /\.(xlsx?|csv|numbers)$/i, icon: 'grid', cls: tone('green').soft },
  { re: /\.(zip|rar|7z)$/i, icon: 'archive', cls: tone('amber').soft },
]
const kindOf = (f) => KINDS.find((k) => k.re.test(f.name)) || (/^image\//.test(f.type) ? KINDS[2] : { icon: 'file', cls: 'bg-surface-3 text-ink-3' })

// Prototype only: nothing is uploaded. A timer fills each new file's progress bar to 100% so the list behaves like a real upload.
const timers = {}
function fakeUpload(key) {
  clearInterval(timers[key])
  progress[key] = 0
  timers[key] = setInterval(() => {
    progress[key] = Math.min(100, progress[key] + 6 + Math.random() * 16)
    if (progress[key] >= 100) clearInterval(timers[key])
  }, 140)
}
onBeforeUnmount(() => Object.values(timers).forEach(clearInterval))

function add(picked) {
  if (props.disabled) return
  const incoming = [...(picked || [])]
  if (!incoming.length) return
  let cur = [...(model.value || [])]
  const bad = []
  const take = props.multiple ? incoming : incoming.slice(0, 1)
  if (!props.multiple) incoming.slice(1).forEach((f) => bad.push({ name: f.name, reason: 'Only one file can be added here' }))
  for (const f of take) {
    if (!accepts(f)) bad.push({ name: f.name, reason: `File type not accepted${acceptLabel.value ? ` (${acceptLabel.value} only)` : ''}` })
    else if (props.maxSize && f.size > props.maxSize * 1024 * 1024) bad.push({ name: f.name, reason: `${fmtSize(f.size)} is over the ${props.maxSize} MB limit` })
    else if (props.multiple && cur.some((c) => keyOf(c) === keyOf(f))) bad.push({ name: f.name, reason: 'Already added' })
    else if (props.multiple && props.maxFiles && cur.length >= props.maxFiles) bad.push({ name: f.name, reason: `No more than ${props.maxFiles} files` })
    else {
      const item = { name: f.name, size: f.size, type: f.type || '', file: f }
      cur = props.multiple ? [...cur, item] : [item]
      if (!props.manual) fakeUpload(keyOf(item))
    }
  }
  model.value = cur
  rejected.value = bad
  if (bad.length) emit('reject', bad)
}
function remove(key) {
  clearInterval(timers[key])
  delete progress[key]
  model.value = (model.value || []).filter((f) => keyOf(f) !== key)
}
const dismiss = (i) => rejected.value.splice(i, 1)
function browse() { if (!props.disabled) input.value?.click() }
function onPick(e) { add(e.target.files); e.target.value = '' } // reset so picking the same file again still fires change

// dragenter / dragleave fire for every child element, so count them to know when the pointer really leaves the zone.
let depth = 0
function onEnter() { if (props.disabled) return; depth++; over.value = true }
function onLeave() { depth = Math.max(0, depth - 1); if (!depth) over.value = false }
function onOver(e) { if (e.dataTransfer) e.dataTransfer.dropEffect = props.disabled ? 'none' : 'copy' }
function onDrop(e) { depth = 0; over.value = false; add(e.dataTransfer?.files) }

const zoneTitle = computed(() => props.title || (props.multiple ? 'Drag files here' : 'Drag a file here'))
const zoneCls = computed(() => [
  'outline-none transition-colors focus-visible:focus-ring',
  over.value ? 'border-brand-500 bg-brand-50' : props.error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong',
  props.disabled ? 'cursor-not-allowed bg-surface-2 opacity-60' : !over.value && 'hover:border-ink-4 hover:bg-surface-2',
])
</script>
<template>
  <div class="min-w-0">
    <input ref="input" type="file" class="hidden" :accept="accept" :multiple="multiple" :disabled="disabled" tabindex="-1" aria-hidden="true" @change="onPick" />
    <div role="button" :tabindex="disabled ? -1 : 0" :aria-disabled="disabled || undefined" :aria-describedby="hintText ? `${uid}-hint` : undefined"
      :class="[zoneCls, compact ? 'flex min-h-[38px] items-center gap-2.5 rounded-lg border border-dashed px-3 py-1.5' : 'flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-6 text-center sm:px-6 sm:py-7']"
      @click="browse" @keydown.enter.prevent="browse" @keydown.space.prevent="browse"
      @dragenter.prevent="onEnter" @dragover.prevent="onOver" @dragleave="onLeave" @drop.prevent="onDrop">
      <template v-if="compact">
        <Icon name="upload-cloud" :class="['!size-4', over ? 'text-brand-600' : 'text-ink-4']" />
        <span class="min-w-0 flex-1 truncate text-[13.5px] text-ink-2">{{ zoneTitle }}<span v-if="hintText" :id="`${uid}-hint`" class="text-ink-4"> · {{ hintText }}</span></span>
        <span v-if="!disabled" class="shrink-0 text-[13px] font-semibold text-brand-700">Browse</span>
      </template>
      <template v-else>
        <span :class="['mb-3 grid size-10 place-items-center rounded-full [&_svg]:size-5', over ? 'bg-brand-100 text-brand-700' : 'bg-surface-3 text-ink-3']"><Icon name="upload-cloud" /></span>
        <p class="text-[13.5px] text-ink-2">{{ over ? 'Drop to add' : zoneTitle }}<template v-if="!over && !disabled"> or <span class="font-semibold text-brand-700 underline-offset-2 hover:underline">browse</span></template></p>
        <p v-if="hintText" :id="`${uid}-hint`" class="mt-1 text-[12.5px] text-ink-3">{{ hintText }}</p>
      </template>
    </div>

    <ul v-if="files.length || rejected.length" :class="['flex flex-col gap-2', compact ? 'mt-2' : 'mt-3']" aria-label="Files" aria-live="polite">
      <li v-for="f in files" :key="f.key" :class="['flex items-center gap-3 rounded-lg border border-line bg-surface', compact ? 'px-2.5 py-1.5' : 'px-3 py-2.5']">
        <span :class="['grid shrink-0 place-items-center rounded-lg [&_svg]:size-4', compact ? 'size-7' : 'size-9', kindOf(f).cls]"><Icon :name="kindOf(f).icon" /></span>
        <div class="min-w-0 flex-1">
          <div class="flex items-baseline gap-2">
            <span class="min-w-0 flex-1 truncate text-[13.5px] font-medium text-ink" :title="f.name">{{ f.name }}</span>
            <span class="num shrink-0 text-[12px] text-ink-3">{{ fmtSize(f.size) }}</span>
          </div>
          <div v-if="f.pct < 100" class="mt-1.5 flex items-center gap-2">
            <div role="progressbar" :aria-label="`Uploading ${f.name}`" :aria-valuenow="Math.round(f.pct)" aria-valuemin="0" aria-valuemax="100" class="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-3">
              <i class="block h-full rounded-full bg-brand-500 transition-[width] duration-150" :style="{ width: f.pct + '%' }" />
            </div>
            <span class="num w-9 shrink-0 text-right text-[11.5px] text-ink-3">{{ Math.round(f.pct) }}%</span>
          </div>
          <div v-else-if="!compact" class="mt-0.5 flex items-center gap-1 text-[12px] text-emerald-700 dark:text-emerald-300 [&_svg]:size-3.5"><Icon name="check-circle" />{{ manual ? 'Ready to send' : 'Uploaded' }}</div>
        </div>
        <Btn variant="ghost" size="sm" icon="x" :title="`Remove ${f.name}`" :disabled="disabled" @click="remove(f.key)" />
      </li>
      <li v-for="(r, i) in rejected" :key="'r' + i + r.name" role="alert"
        :class="['flex items-center gap-3 rounded-lg border border-red-200 bg-red-50 dark:border-red-500/30 dark:bg-red-500/10', compact ? 'px-2.5 py-1.5' : 'px-3 py-2.5']">
        <span :class="['grid shrink-0 place-items-center rounded-lg bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-300 [&_svg]:size-4', compact ? 'size-7' : 'size-9']"><Icon name="alert-circle" /></span>
        <div class="min-w-0 flex-1">
          <div class="truncate text-[13.5px] font-medium text-ink" :title="r.name">{{ r.name }}</div>
          <div class="text-[12px] text-red-700 dark:text-red-300">{{ r.reason }}</div>
        </div>
        <Btn variant="ghost" size="sm" icon="x" :title="`Dismiss ${r.name}`" @click="dismiss(i)" />
      </li>
    </ul>
  </div>
</template>
