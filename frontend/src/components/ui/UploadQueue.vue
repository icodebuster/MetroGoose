<script setup>
/**
 * The list of files being uploaded: a progress bar and the right actions on every row, the overall progress on top.
 * <UploadQueue :items="uploads" @pause="pause" @resume="resume" @retry="retry" @cancel="cancel"
 *   @remove="remove" @clear-done="clearDone" />
 * items: [{ id, name, size (bytes), progress (0 to 1), status, error? }].
 * status: 'queued' | 'uploading' | 'paused' | 'done' | 'error' | 'cancelled'. error: the message on a failed row.
 * The parent owns the list: this only draws it and emits what the user asked for, each with the item.
 * Nothing changes until you change items.
 * Buttons by status: uploading (Pause, Cancel) · queued (Cancel) · paused (Resume, Cancel) ·
 * error and cancelled (Retry, Remove) · done (Remove). A button is only drawn when you listen for its event,
 * so leave out @pause and @resume when uploads cannot be paused.
 * The header shows the overall progress, weighted by file size, and "3 of 5 uploaded". Cancelled files are
 * left out of both. Clear finished emits `clear-done`.
 * floating: a panel pinned to the bottom right corner of the window, as mail apps do. The arrow in its header
 * folds it away (v-model:collapsed), and it is not drawn at all while items is empty.
 * compact: one line per file. title: replaces the header text.
 * Screen readers hear a summary when a file finishes, fails or pauses, not every percent.
 */
import { computed, getCurrentInstance, nextTick, ref, useId } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import FileIcon from './FileIcon.vue'
const props = defineProps({
  items: { type: Array, default: () => [] },
  title: String,
  floating: Boolean,
  compact: Boolean,
})
const collapsed = defineModel('collapsed', { type: Boolean, default: false })
const emit = defineEmits(['pause', 'resume', 'retry', 'cancel', 'remove', 'clear-done'])
const uid = 'uq-' + useId()
const root = ref(null)

// A button is drawn only for events the parent listens to.
const inst = getCurrentInstance()
const ON = { pause: 'onPause', resume: 'onResume', retry: 'onRetry', cancel: 'onCancel', remove: 'onRemove', 'clear-done': 'onClearDone' }
const can = (name) => !!inst?.vnode?.props?.[ON[name]]
const BUTTONS = { uploading: ['pause', 'cancel'], queued: ['cancel'], paused: ['resume', 'cancel'], error: ['retry', 'remove'], cancelled: ['retry', 'remove'], done: ['remove'] }
const ACT = {
  pause: { icon: 'pause', label: 'Pause' }, resume: { icon: 'play', label: 'Resume' }, retry: { icon: 'refresh', label: 'Retry' },
  cancel: { icon: 'x', label: 'Cancel' }, remove: { icon: 'x', label: 'Remove' },
}

function fmtSize(b) {
  if (!(b >= 0)) return ''
  if (b < 1024) return `${Math.round(b)} B`
  if (b < 1024 ** 2) return `${Math.round(b / 1024)} KB`
  if (b < 1024 ** 3) return `${(b / 1024 ** 2).toFixed(b < 10 * 1024 ** 2 ? 1 : 0)} MB`
  return `${(b / 1024 ** 3).toFixed(1)} GB`
}
const rows = computed(() => (props.items || []).map((raw, i) => {
  const status = BUTTONS[raw.status] ? raw.status : 'queued'
  const p = status === 'done' ? 1 : Math.max(0, Math.min(1, Number(raw.progress) || 0))
  const size = raw.size >= 0 ? raw.size : null
  return {
    raw, key: raw.id ?? `${raw.name}-${i}`, name: String(raw.name ?? 'File'), status, p, pct: Math.round(p * 100), size,
    total: size == null ? '' : fmtSize(size), sent: size == null ? '' : fmtSize(size * p),
    moving: status === 'uploading' || status === 'paused' || status === 'queued',
    buttons: BUTTONS[status].filter(can),
  }
}))
const count = (st) => rows.value.filter((r) => r.status === st).length
const stats = computed(() => {
  const live = rows.value.filter((r) => r.status !== 'cancelled')
  // Weighted by size when every file has one, so a 40 MB render counts for more than a 20 KB note.
  const sized = live.every((r) => r.size > 0)
  const sum = live.reduce((a, r) => a + (sized ? r.size : 1), 0)
  const overall = sum ? live.reduce((a, r) => a + (sized ? r.size : 1) * r.p, 0) / sum : 0
  return { total: live.length, done: count('done'), failed: count('error'), uploading: count('uploading'), queued: count('queued'), paused: count('paused'), overall, pct: Math.round(overall * 100) }
})
const files = (n) => `${n} ${n === 1 ? 'file' : 'files'}`
const heading = computed(() => {
  const s = stats.value
  if (props.title) return props.title
  if (s.uploading) return `Uploading ${files(s.uploading + s.queued)}`
  if (s.queued) return `${files(s.queued)} waiting`
  if (s.paused) return s.paused === 1 ? 'Upload paused' : 'Uploads paused'
  if (s.failed) return `${s.failed} ${s.failed === 1 ? 'upload' : 'uploads'} failed`
  if (s.total && s.done === s.total) return s.total === 1 ? 'Upload complete' : 'Uploads complete'
  return 'Uploads'
})
const tally = computed(() => `${stats.value.done} of ${stats.value.total} uploaded`)
const summary = computed(() => {
  const s = stats.value
  if (!s.total) return ''
  return [tally.value, s.failed && `${s.failed} failed`, s.paused && `${s.paused} paused`].filter(Boolean).join(', ')
})
const barTone = computed(() => {
  const s = stats.value
  if (s.failed && !s.uploading && !s.queued) return 'bg-red-500'
  return s.total && s.done === s.total ? 'bg-emerald-500' : 'bg-brand-500'
})

/** Emit, then keep the keyboard where it was: when the row (or its button) is gone, focus moves to the row that took its place. */
function act(name, row, e) {
  const li = e.currentTarget.closest('[data-upload-row]')
  const at = li ? [...li.parentElement.children].indexOf(li) : 0
  const inside = root.value?.contains(document.activeElement)
  emit(name, row.raw)
  if (inside) nextTick(() => {
    if (!root.value || root.value.contains(document.activeElement)) return
    const all = root.value.querySelectorAll('[data-upload-row]')
    const next = all[Math.min(at, all.length - 1)]?.querySelector('button') || root.value.querySelector('button') || root.value
    next.focus({ preventScroll: true })
  })
}
const ICON_BTN = 'grid size-7 shrink-0 place-items-center rounded-md text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring [&_svg]:size-3.5'
</script>
<template>
  <section v-if="!floating || rows.length" ref="root" tabindex="-1" :aria-label="title || 'Uploads'" :data-collapsed="floating && collapsed ? '' : undefined"
    :class="['@container min-w-0 overflow-hidden rounded-xl border border-line bg-surface outline-none',
      floating ? 'fixed bottom-4 right-4 z-[60] w-[400px] max-w-[calc(100%-32px)] shadow-xl dark:ring-1 dark:ring-line' : 'relative w-full shadow-xs']">
    <span class="sr-only" role="status" aria-live="polite">{{ summary }}</span>

    <header v-if="rows.length" :class="['flex items-center gap-1.5 px-3.5', compact ? 'py-2' : 'py-2.5', !(floating && collapsed) && 'border-b border-line']">
      <div class="min-w-0 flex-1">
        <div class="flex items-baseline gap-2">
          <h3 class="min-w-0 truncate text-[13.5px] font-semibold leading-5 text-ink">{{ heading }}</h3>
          <span class="num shrink-0 text-[12px] text-ink-3">{{ stats.pct }}%</span>
        </div>
        <div class="mt-1 flex items-center gap-2.5">
          <div role="progressbar" aria-label="Overall upload progress" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="stats.pct" class="h-1.5 min-w-0 flex-1 overflow-hidden rounded-full bg-surface-3">
            <i :class="['block h-full rounded-full transition-[width] duration-200 motion-reduce:transition-none', barTone]" :style="{ width: stats.overall * 100 + '%' }" />
          </div>
          <span class="num shrink-0 text-[12px] leading-[18px] text-ink-3">{{ tally }}</span>
        </div>
      </div>
      <Btn v-if="stats.done && can('clear-done')" size="sm" variant="ghost" class="ml-1.5" title="Clear finished uploads" @click="act('clear-done', { raw: undefined }, $event)"><span>Clear<span class="hidden @sm:inline"> finished</span></span></Btn>
      <button v-if="floating" type="button" :aria-expanded="!collapsed" :aria-controls="`${uid}-list`" :aria-label="collapsed ? 'Show the uploads' : 'Hide the uploads'" :title="collapsed ? 'Show' : 'Hide'"
        :class="ICON_BTN" @click="collapsed = !collapsed"><Icon :name="collapsed ? 'chevron-up' : 'chevron-down'" class="!size-4" /></button>
    </header>

    <ul v-if="rows.length" v-show="!(floating && collapsed)" :id="`${uid}-list`" :class="['divide-y divide-line', floating && 'max-h-[min(320px,calc(var(--vh)-180px))] overflow-y-auto overscroll-contain']">
      <li v-for="r in rows" :key="r.key" data-upload-row :data-status="r.status" :class="['flex items-center', compact ? 'gap-2.5 py-1.5 pl-3 pr-2' : 'gap-3 py-2.5 pl-3.5 pr-2.5']">
        <FileIcon :name="r.name" :size="compact ? 'sm' : 'md'" :class="r.status === 'cancelled' && 'opacity-50'" />

        <!-- compact: one line. Name, a short bar from 384px wide, then the state. -->
        <template v-if="compact">
          <span :class="['min-w-0 flex-1 truncate text-[13px] font-medium', r.status === 'cancelled' ? 'text-ink-3 line-through' : 'text-ink']" :title="r.name">{{ r.name }}</span>
          <div v-if="r.moving" role="progressbar" :aria-label="r.name" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="r.pct" class="hidden h-1.5 w-20 shrink-0 overflow-hidden rounded-full bg-surface-3 @sm:block">
            <i :class="['block h-full rounded-full transition-[width] duration-200 motion-reduce:transition-none', r.status === 'paused' ? 'bg-ink-4' : 'bg-brand-500']" :style="{ width: r.pct + '%' }" />
          </div>
          <span v-if="r.status === 'done'" class="flex shrink-0 items-center gap-1 text-[12px] text-ink-3 [&_svg]:size-3.5"><Icon name="check-circle" class="text-emerald-600 dark:text-emerald-400" /><span class="num">{{ r.total || 'Uploaded' }}</span></span>
          <span v-else-if="r.status === 'error'" class="flex shrink-0 items-center gap-1 text-[12px] font-medium text-red-700 dark:text-red-300 [&_svg]:size-3.5" :title="r.raw.error || 'Upload failed'"><Icon name="alert-circle" />Failed</span>
          <span v-else-if="r.status === 'cancelled'" class="shrink-0 text-[12px] text-ink-3">Cancelled</span>
          <span v-else class="num shrink-0 text-right text-[12px] text-ink-3">{{ r.status === 'queued' ? 'Waiting' : r.status === 'paused' ? `Paused ${r.pct}%` : `${r.pct}%` }}</span>
        </template>

        <div v-else class="min-w-0 flex-1">
          <div class="flex items-baseline gap-2">
            <span :class="['min-w-0 flex-1 truncate text-[13.5px] font-medium leading-5', r.status === 'cancelled' ? 'text-ink-3 line-through' : 'text-ink']" :title="r.name">{{ r.name }}</span>
            <span v-if="r.total" class="num shrink-0 text-[12px] text-ink-3"><span v-if="r.status === 'uploading' || r.status === 'paused'" class="hidden @sm:inline">{{ r.sent }} of </span>{{ r.total }}</span>
          </div>
          <div class="mt-0.5 flex h-[18px] items-center gap-2 text-[12px] leading-[18px]">
            <template v-if="r.moving">
              <div role="progressbar" :aria-label="r.name" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="r.pct" class="h-1.5 min-w-0 flex-1 overflow-hidden rounded-full bg-surface-3">
                <i :class="['block h-full rounded-full transition-[width] duration-200 motion-reduce:transition-none', r.status === 'paused' ? 'bg-ink-4' : 'bg-brand-500']" :style="{ width: r.pct + '%' }" />
              </div>
              <span class="num shrink-0 text-right text-ink-3">{{ r.status === 'queued' ? 'Waiting' : r.status === 'paused' ? `Paused · ${r.pct}%` : `${r.pct}%` }}</span>
            </template>
            <span v-else-if="r.status === 'done'" class="flex items-center gap-1 text-emerald-700 dark:text-emerald-300 [&_svg]:size-3.5"><Icon name="check-circle" />Uploaded</span>
            <span v-else-if="r.status === 'error'" class="flex min-w-0 items-center gap-1 text-red-700 dark:text-red-300 [&_svg]:size-3.5" :title="r.raw.error || 'Upload failed'"><Icon name="alert-circle" /><span class="truncate">{{ r.raw.error || 'Upload failed' }}</span></span>
            <span v-else class="text-ink-3">Cancelled</span>
          </div>
        </div>

        <!-- Keyed by position, so Pause turning into Resume keeps the same button, and the keyboard focus with it. -->
        <div v-if="r.buttons.length" class="flex shrink-0 items-center">
          <button v-for="(b, k) in r.buttons" :key="k" type="button" :data-act="b" :aria-label="`${ACT[b].label} ${r.name}`" :title="ACT[b].label" :class="ICON_BTN" @click="act(b, r, $event)"><Icon :name="ACT[b].icon" /></button>
        </div>
      </li>
    </ul>

    <p v-else class="px-4 py-5 text-center text-[13px] text-ink-3">No files are uploading.</p>
  </section>
</template>
