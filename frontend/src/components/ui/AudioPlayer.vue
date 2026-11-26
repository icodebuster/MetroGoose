<script setup>
/**
 * Plays one recording: a voice note, a call recording, a site briefing.
 * <AudioPlayer :src="call.url" title="Call with Mia Chen" sub="Tue 6 Oct, 9:12 am" download />
 * <AudioPlayer :src="note.url" compact />   one line, for a list row or a chat message
 * src: the file. title and sub: the name of the recording and a line under it (who, when). Without a title, give `label` so screen readers can name the player.
 * Controls: play / pause, a scrubber, elapsed and total time, speed, mute and volume, and an optional download.
 * Scrubber: click or drag to move. With the keyboard: Left / Right move 5 seconds (Shift: 15), Page up / down move 10%, Home / End jump to the start and the end.
 * rates: the speeds offered (default 1x, 1.25x, 1.5x, 2x). The pitch is kept.
 * download: true adds a download link (the file is named after the title); a string sets the file name.
 * duration: the length in seconds if you already know it, shown until the file reports its own.
 * preload: metadata (default, reads the length up front) | none (nothing is fetched until play is pressed) | auto.
 * compact: one line with no volume slider; the title sits before the scrubber when there is room.
 * States: a spinner while the file loads or buffers. A file that cannot be played shows `error-text` and Retry, which loads it again
 *   and emits `retry` (change src there if a new link is needed). A stream with no known length shows the elapsed time only and cannot be scrubbed.
 * Only one player on the page plays at a time: starting one pauses the others.
 * Emits play, pause, ended, error and retry. Exposes play(), pause() and seek(seconds).
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
import SelectMenu from './SelectMenu.vue'
import Slider from './Slider.vue'
import Spinner from './Spinner.vue'
const props = defineProps({
  src: String,
  title: String,
  sub: String,
  label: String,
  compact: Boolean,
  download: { type: [Boolean, String], default: false },
  duration: Number,
  rates: { type: Array, default: () => [1, 1.25, 1.5, 2] },
  preload: { type: String, default: 'metadata' },
  errorText: { type: String, default: 'This recording cannot be played.' },
})
const emit = defineEmits(['play', 'pause', 'ended', 'error', 'retry'])

const audio = ref(null)
const playing = ref(false)
const waiting = ref(false) // buffering after play was pressed
const loaded = ref(false) // the file has reported its length
const failed = ref(false)
const now = ref(0)
const total = ref(NaN) // NaN: not known yet. Infinity: a stream with no length.
const rate = ref(1)
const volume = ref(100)
const muted = ref(false)

const known = computed(() => Number.isFinite(total.value) && total.value > 0)
const shownTotal = computed(() => (known.value ? total.value : !loaded.value && props.duration > 0 ? props.duration : NaN))
const loading = computed(() => !failed.value && !!props.src && ((props.preload !== 'none' && !loaded.value) || waiting.value))
const canPlay = computed(() => !!props.src && !failed.value)
const pct = computed(() => (known.value ? Math.min(100, Math.max(0, (now.value / total.value) * 100)) : 0))
const name = computed(() => props.label || props.title || 'Recording')
const silent = computed(() => muted.value || volume.value === 0)

function clock(s) {
  if (!Number.isFinite(s) || s < 0) return '-:--'
  const t = Math.floor(s), h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), sec = String(t % 60).padStart(2, '0')
  return h ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`
}
function spoken(s) {
  const t = Math.max(0, Math.floor(s || 0)), m = Math.floor(t / 60), sec = t % 60
  return `${m ? `${m} min ` : ''}${sec} sec`
}
const valueText = computed(() => (known.value ? `${spoken(now.value)} of ${spoken(total.value)}` : spoken(now.value)))
const rateOptions = computed(() => props.rates.map((r) => ({ value: r, label: `${r}x` })))
const fileName = computed(() => (typeof props.download === 'string' && props.download ? props.download : props.title || 'recording'))

// While it plays, the position is read every frame so the bar moves smoothly (timeupdate only fires a few times a second).
let frame = 0
function follow() {
  cancelAnimationFrame(frame)
  const step = () => { if (audio.value && !dragging.value) now.value = audio.value.currentTime; if (playing.value) frame = requestAnimationFrame(step) }
  frame = requestAnimationFrame(step)
}
function readLength() {
  const d = audio.value?.duration
  if (d == null || Number.isNaN(d)) return
  total.value = d
  loaded.value = true
}
function onPlay() { playing.value = true; follow(); emit('play') }
function onPause() { playing.value = false; waiting.value = false; cancelAnimationFrame(frame); emit('pause') }
function onEnded() { playing.value = false; waiting.value = false; emit('ended') }
function onTime() { if (!dragging.value && audio.value) now.value = audio.value.currentTime }
function onError() {
  if (!props.src) return
  failed.value = true; playing.value = false; waiting.value = false
  emit('error', audio.value?.error || null)
}
function play() {
  if (!canPlay.value || !audio.value) return
  if (known.value && now.value >= total.value - 0.05) seek(0)
  const p = audio.value.play()
  // play() is refused when the browser blocks sound or the file is swapped mid-request: the error event covers a real failure.
  if (p?.catch) p.catch(() => {})
}
function pause() { audio.value?.pause() }
function toggle() { playing.value ? pause() : play() }
function seek(s) {
  if (!audio.value || !known.value) return
  const t = Math.min(total.value, Math.max(0, s))
  now.value = t
  try { audio.value.currentTime = t } catch { /* not seekable yet */ }
}
function reset() {
  failed.value = false; loaded.value = false; playing.value = false; waiting.value = false
  now.value = 0; total.value = NaN
}
function retry() {
  reset()
  emit('retry')
  audio.value?.load()
}
watch(() => props.src, reset)
watch(rate, (r) => { if (audio.value) audio.value.playbackRate = r })
watch([volume, muted], () => { if (audio.value) { audio.value.volume = volume.value / 100; audio.value.muted = muted.value } })
// The browser resets the speed when a new file loads.
function onLoadStart() { if (audio.value) { audio.value.playbackRate = rate.value; audio.value.defaultPlaybackRate = rate.value } }
function toggleMute() {
  if (!muted.value && volume.value === 0) { volume.value = 60; return } // "unmute" from a slider left at zero
  muted.value = !muted.value
}

// One at a time: `play` does not bubble, so it is caught on the way down. Any other audio or video that starts pauses this one.
function onAnyPlay(e) { if (e.target !== audio.value && playing.value) pause() }
onMounted(() => document.addEventListener('play', onAnyPlay, true))
onBeforeUnmount(() => {
  document.removeEventListener('play', onAnyPlay, true)
  cancelAnimationFrame(frame)
  endDrag?.()
  audio.value?.pause()
})

// Scrubber
const track = ref(null)
const dragging = ref(false)
let endDrag = null
// clientX and the track's rect are both in screen px, so the ratio holds at any UI zoom.
function timeAt(e) {
  const r = track.value.getBoundingClientRect()
  return Math.min(1, Math.max(0, (e.clientX - r.left) / (r.width || 1))) * total.value
}
function onTrackDown(e) {
  if (!known.value || failed.value || e.button !== 0) return
  e.preventDefault()
  track.value.focus({ preventScroll: true })
  dragging.value = true
  now.value = timeAt(e)
  const move = (ev) => { now.value = timeAt(ev) }
  const up = () => {
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', up)
    window.removeEventListener('pointercancel', up)
    endDrag = null
    dragging.value = false
    seek(now.value)
  }
  endDrag = up
  window.addEventListener('pointermove', move)
  window.addEventListener('pointerup', up)
  window.addEventListener('pointercancel', up)
}
function onTrackKey(e) {
  if (!known.value || failed.value) return
  const small = e.shiftKey ? 15 : 5
  const d = { ArrowRight: small, ArrowUp: small, ArrowLeft: -small, ArrowDown: -small, PageUp: total.value / 10, PageDown: -total.value / 10 }[e.key]
  const t = d != null ? now.value + d : e.key === 'Home' ? 0 : e.key === 'End' ? total.value : null
  if (t == null) return
  e.preventDefault()
  seek(t)
}

defineExpose({ play, pause, seek })
const TOOL = 'grid size-8 shrink-0 place-items-center rounded-lg text-ink-3 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring [&_svg]:size-[18px]'
const RATE = 'num h-8 shrink-0 justify-center rounded-lg px-1.5 text-[12.5px] font-semibold text-ink-2 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring data-[open]:bg-surface-3'
</script>
<template>
  <div role="group" :aria-label="name" data-audio-player :data-state="failed ? 'error' : loading ? 'loading' : playing ? 'playing' : 'paused'"
    :class="['@container min-w-0', compact ? 'w-full' : 'w-full rounded-xl border border-line bg-surface p-3 shadow-xs']">
    <audio ref="audio" :src="src || undefined" :preload="preload" class="hidden"
      @loadstart="onLoadStart" @loadedmetadata="readLength" @durationchange="readLength" @timeupdate="onTime"
      @play="onPlay" @pause="onPause" @ended="onEnded" @waiting="waiting = true" @playing="waiting = false" @canplay="waiting = false" @error="onError" />
    <div :class="['flex min-w-0 items-center', compact ? 'gap-2' : 'gap-3']">
      <button type="button" :disabled="!canPlay" :aria-label="playing ? `Pause ${name}` : `Play ${name}`" :title="playing ? 'Pause' : 'Play'" data-audio-toggle
        :class="['relative grid shrink-0 place-items-center rounded-full focus-visible:focus-ring', compact ? 'size-8 [&_svg]:size-4' : 'size-10 [&_svg]:size-[18px]',
          canPlay ? 'bg-brand-500 text-on-brand hover:bg-brand-600' : 'bg-surface-3 text-ink-4']" @click="toggle">
        <Spinner v-if="loading" size="sm" tone="current" />
        <Icon v-else-if="failed" name="alert-circle" />
        <Icon v-else :name="playing ? 'pause' : 'play'" :class="!playing && 'translate-x-px'" />
      </button>

      <!-- Title on its own line, then the bar and the tools. When the bar would get too short the tools wrap under it. -->
      <div :class="['flex min-w-0 flex-1 items-center', compact ? 'gap-1' : 'flex-wrap gap-x-2 gap-y-1']">
        <div v-if="!compact && (title || sub)" class="min-w-0 basis-full">
          <div v-if="title" class="truncate text-[13.5px] font-semibold leading-5 text-ink" :title="title">{{ title }}</div>
          <div v-if="sub" class="truncate text-[12.5px] leading-[18px] text-ink-3" :title="sub">{{ sub }}</div>
        </div>

        <div v-if="failed || !src" :role="src ? 'alert' : undefined" data-audio-error
          :class="['flex min-w-0 flex-1 flex-wrap items-center gap-x-2 gap-y-0.5 text-[12.5px] leading-5', src ? 'text-red-700 dark:text-red-300' : 'text-ink-3']">
          <span class="min-w-0 [overflow-wrap:anywhere]">{{ src ? errorText : 'There is no recording to play.' }}</span>
          <button v-if="src" type="button" class="shrink-0 rounded font-semibold text-ink-2 underline decoration-line-strong underline-offset-2 hover:text-ink focus-visible:focus-ring" data-audio-retry @click="retry">Retry</button>
        </div>
        <div v-else :class="['flex min-w-0 flex-1 items-center gap-2', !compact && 'basis-40']">
          <span v-if="compact && title" class="hidden min-w-0 max-w-[40%] shrink truncate text-[13px] font-semibold text-ink @md:block" :title="title">{{ title }}</span>
          <span class="num shrink-0 text-[12px] leading-4 text-ink-3" data-audio-now>{{ clock(now) }}</span>
          <div ref="track" role="slider" :tabindex="known ? 0 : -1" aria-label="Position" aria-orientation="horizontal" :aria-disabled="!known || undefined"
            aria-valuemin="0" :aria-valuemax="known ? Math.round(total) : 0" :aria-valuenow="Math.round(now)" :aria-valuetext="valueText" data-audio-track
            :class="['group relative mx-1.5 flex h-5 min-w-8 flex-1 touch-none select-none items-center rounded-full outline-none', known ? 'cursor-pointer' : 'cursor-default']"
            @pointerdown="onTrackDown" @keydown="onTrackKey">
            <div class="absolute inset-x-0 h-1.5 overflow-hidden rounded-full bg-line dark:bg-line-strong">
              <div v-if="known" class="h-full rounded-full bg-brand-500" :style="{ width: pct + '%' }" />
              <!-- No known length: a soft stripe instead of progress -->
              <div v-else-if="loaded" class="h-full w-full animate-pulse bg-brand-500/40 motion-reduce:animate-none" />
            </div>
            <span v-if="known" aria-hidden="true"
              :class="['absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-brand-500 bg-surface shadow-sm transition-shadow group-focus-visible:focus-ring',
                dragging ? 'ring-4 ring-brand-500/20' : 'group-hover:ring-4 group-hover:ring-brand-500/15']" :style="{ left: pct + '%' }" />
          </div>
          <span v-if="known || !loaded" class="num shrink-0 text-[12px] leading-4 text-ink-3" data-audio-total>{{ clock(shownTotal) }}</span>
          <span v-else class="shrink-0 text-[12px] leading-4 text-ink-3" data-audio-total>Length unknown</span>
        </div>

        <div v-if="src && !failed" :class="['flex shrink-0 items-center', !compact && 'ml-auto gap-0.5']">
          <SelectMenu v-model="rate" :options="rateOptions" variant="bare" :caret="false" align="right" aria-label="Playback speed" title="Playback speed" :class="RATE" />
          <button type="button" :aria-label="silent ? 'Unmute' : 'Mute'" :aria-pressed="silent" :title="silent ? 'Unmute' : 'Mute'" data-audio-mute
            :class="[TOOL, compact && 'hidden @xs:grid']" @click="toggleMute">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M11 5 6 9H2v6h4l5 4V5z" />
              <template v-if="silent"><path d="m22 9-6 6" /><path d="m16 9 6 6" /></template>
              <template v-else><path d="M15.5 8.5a5 5 0 0 1 0 7" /><path v-if="volume > 50" d="M19 5a10 10 0 0 1 0 14" /></template>
            </svg>
          </button>
          <Slider v-if="!compact" v-model="volume" :min="0" :max="100" :step="5" tooltip="never" label="Volume" :format="(v) => v + '%'" :disabled="muted" class="hidden w-20 @md:block" />
          <a v-if="download" :href="src" :download="fileName" :aria-label="`Download ${name}`" title="Download" data-audio-download :class="[TOOL, compact && 'hidden @xs:grid']"><Icon name="download" /></a>
        </div>
      </div>
    </div>
  </div>
</template>
