<script setup>
/**
 * Getting-started checklist: the few steps a new account, project or person has to finish, with progress and the next step opened.
 * <OnboardingChecklist :items="steps" collapsible dismissible storage-key="metrogoose.setup" @action="run" @toggle="(item) => (item.done = !item.done)" />
 * items: [{ id, title, desc?, done, to?, action?, optional? }]. The parent owns `done`: set it when the step is really finished.
 *   action: the label of the step's button, which emits `action` with the item. With `to` the button is also a link to that route.
 *   optional: listed like the others but not counted. "3 of 5" and "All set" follow the required steps only.
 * The first unfinished step is open with its description and button. A click on another title opens that one instead.
 * Listening to @toggle turns the circles into tick boxes, for steps a person marks done by hand. Without it they only show the state.
 * title (default "Getting started"). progress: ring (default) | bar.
 * collapsible: the header folds the list away. v-model:open says whether the list shows.
 * When every required step is done the header reads "All set" (done-title, done-text) and `complete` is emitted. dismissible adds
 * a Dismiss button there: it emits `dismiss` and takes the checklist away (v-model:dismissed).
 * storage-key: remembers folded and dismissed in localStorage under that key, and they win over the v-models when the page loads.
 * floating: a launcher pinned to the bottom right of the window that opens the list in a panel above it; Esc closes the panel.
 *   It starts closed. It is position: fixed, so an ancestor with a CSS transform becomes the corner it sits in.
 * Slots: #item="{ item }" under an open step's description, #footer under the list. Exposes reset(): show it again, unfolded.
 */
import { computed, getCurrentInstance, nextTick, ref, useId, useSlots, watch } from 'vue'
import Btn from './Btn.vue'
import Icon from './Icon.vue'
import ProgressBar from './ProgressBar.vue'
import ProgressRing from './ProgressRing.vue'
const props = defineProps({
  items: { type: Array, required: true },
  title: { type: String, default: 'Getting started' },
  progress: { type: String, default: 'ring' },
  collapsible: Boolean,
  dismissible: Boolean,
  floating: Boolean,
  storageKey: String,
  doneTitle: { type: String, default: 'All set' },
  doneText: { type: String, default: 'Every step is done.' },
})
const open = defineModel('open', { type: Boolean, default: undefined })
const dismissed = defineModel('dismissed', { type: Boolean, default: false })
const emit = defineEmits(['action', 'toggle', 'complete', 'dismiss'])
const slots = useSlots()
const inst = getCurrentInstance()
const tickable = () => !!inst?.vnode?.props?.onToggle
const uid = 'ob-' + useId()
const panel = ref(null), launcher = ref(null)

/* ---- folded and dismissed: local, mirrored to the v-models and to storage ---- */
function stored() {
  if (!props.storageKey) return {}
  try { return JSON.parse(localStorage.getItem(props.storageKey) || '{}') || {} } catch { return {} }
}
const was = stored()
const shown = ref(typeof was.open === 'boolean' ? was.open : open.value ?? !props.floating)
const gone = ref(typeof was.dismissed === 'boolean' ? was.dismissed : dismissed.value)
if (open.value !== undefined && open.value !== shown.value) open.value = shown.value
if (dismissed.value !== gone.value) dismissed.value = gone.value
watch(open, (v) => { if (v !== undefined) shown.value = v })
watch(dismissed, (v) => { gone.value = v })
function save() {
  if (!props.storageKey) return
  try { localStorage.setItem(props.storageKey, JSON.stringify({ open: shown.value, dismissed: gone.value })) } catch { /* storage unavailable */ }
}
function setOpen(v) { shown.value = v; open.value = v; save() }
function dismiss() { gone.value = true; dismissed.value = true; save(); emit('dismiss') }
function reset() { gone.value = false; dismissed.value = false; setOpen(!props.floating) }
defineExpose({ reset })

/* ---- progress ---- */
const counted = computed(() => { const req = props.items.filter((i) => !i.optional); return req.length ? req : props.items })
const done = computed(() => counted.value.filter((i) => i.done).length)
const total = computed(() => counted.value.length)
const pct = computed(() => (total.value ? Math.round((done.value / total.value) * 100) : 0))
const allSet = computed(() => total.value > 0 && done.value === total.value)
const left = computed(() => props.items.filter((i) => i.optional && !i.done).length)
const next = computed(() => props.items.find((i) => !i.done && !i.optional) || props.items.find((i) => !i.done) || null)
watch(allSet, (v) => { if (v) emit('complete') })

/* ---- one step is open: the next unfinished one, until the person picks another ---- */
const picked = ref(undefined) // undefined: follow `next`. null: all closed.
const openId = computed(() => (picked.value !== undefined ? picked.value : next.value?.id ?? null))
watch(() => props.items.map((i) => `${i.id}:${i.done ? 1 : 0}`).join(), () => { picked.value = undefined })
const hasMore = (it) => !!(it.desc || slots.item || (!it.done && (it.action || it.to)))
const pick = (it) => { picked.value = openId.value === it.id ? null : it.id }

/* ---- floating: the panel is a small dialog that opens above its launcher ---- */
function toggle() {
  setOpen(!shown.value)
  if (shown.value) nextTick(() => panel.value?.focus({ preventScroll: true }))
}
function close() { setOpen(false); nextTick(() => launcher.value?.focus({ preventScroll: true })) }
function onEsc(e) { if (props.floating && shown.value) { e.stopPropagation(); close() } }
const listOn = computed(() => props.floating || !props.collapsible || shown.value)
const TICK = 'mt-px grid size-5 shrink-0 place-items-center rounded-full border-[1.5px] transition-colors [&_svg]:size-3'
</script>
<template>
  <!-- Floating: a strip along the bottom of the window (or of the transformed ancestor), so the panel can never be wider than it. Clicks pass through the empty part. -->
  <div v-if="!gone" :class="floating ? 'pointer-events-none fixed inset-x-4 bottom-4 z-[60] flex flex-col items-end gap-2 [&>*]:pointer-events-auto' : 'min-w-0'" @keydown.esc="onEsc">
    <section v-if="!floating || shown" :id="`${uid}-panel`" ref="panel" :role="floating ? 'dialog' : 'region'" :aria-label="title" :tabindex="floating ? -1 : undefined"
      :class="['min-w-0 rounded-xl border border-line bg-surface outline-none', floating ? 'max-h-[calc(var(--vh)-96px)] w-[360px] max-w-full overflow-y-auto shadow-xl' : 'overflow-hidden shadow-xs']">
      <header class="flex items-center gap-3 px-4 py-3.5">
        <span v-if="allSet" class="grid size-10 shrink-0 place-items-center rounded-full bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300 [&_svg]:size-5" aria-hidden="true"><Icon name="check" /></span>
        <ProgressRing v-else-if="progress !== 'bar'" :value="pct" :label="`${done}/${total}`" class="num text-ink" aria-hidden="true" />
        <div class="min-w-0 flex-1">
          <h3 class="flex flex-wrap items-baseline gap-x-2 text-[14.5px] font-semibold leading-5 text-ink">
            <span>{{ allSet ? doneTitle : title }}</span>
            <span v-if="total" data-count class="num text-[12.5px] font-medium text-ink-3">{{ done }} of {{ total }}</span>
          </h3>
          <p :class="['mt-0.5 text-[12.5px] leading-[18px] text-ink-3', !allSet && 'truncate']">
            <template v-if="allSet">{{ left ? `${doneText} ${left} optional ${left === 1 ? 'step' : 'steps'} left.` : doneText }}</template>
            <template v-else-if="next">Next: {{ next.title }}</template>
            <template v-else>No steps yet.</template>
          </p>
        </div>
        <Btn v-if="allSet && dismissible" size="sm" data-dismiss @click="dismiss">Dismiss</Btn>
        <Btn v-if="floating" variant="ghost" size="sm" icon="x" title="Close" @click="close" />
        <Btn v-else-if="collapsible" variant="ghost" size="sm" :icon="shown ? 'chevron-up' : 'chevron-down'" :title="shown ? 'Hide the steps' : 'Show the steps'" :aria-expanded="shown" :aria-controls="`${uid}-list`" @click="setOpen(!shown)" />
      </header>
      <div v-if="progress === 'bar' && !allSet" class="px-4 pb-3.5"><ProgressBar :value="pct" size="sm" role="progressbar" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100" :aria-label="`${title}: ${done} of ${total} done`" /></div>
      <ol v-show="listOn" :id="`${uid}-list`" class="border-t border-line">
        <li v-for="(it, k) in items" :key="it.id" :data-step="it.id" :data-done="it.done ? 1 : 0" :class="['flex items-start gap-3 border-b border-line px-4 py-2.5 last:border-b-0', openId === it.id && !it.done && 'bg-surface-2']">
          <button v-if="tickable()" type="button" role="checkbox" :aria-checked="!!it.done" :aria-label="`${it.title}, done`" :title="it.done ? 'Mark as not done' : 'Mark as done'" @click="emit('toggle', it)"
            :class="[TICK, 'focus-visible:focus-ring', it.done ? 'border-brand-500 bg-brand-500 text-on-brand hover:bg-brand-600' : 'border-line-strong bg-surface text-transparent hover:border-brand-500 hover:text-brand-600']"><Icon name="check" /></button>
          <span v-else :class="[TICK, it.done ? 'border-brand-500 bg-brand-500 text-on-brand' : 'border-line-strong bg-surface']" aria-hidden="true"><Icon v-if="it.done" name="check" /></span>
          <div class="min-w-0 flex-1">
            <component :is="hasMore(it) ? 'button' : 'div'" :type="hasMore(it) ? 'button' : undefined" :aria-expanded="hasMore(it) ? openId === it.id : undefined" :aria-controls="hasMore(it) ? `${uid}-${k}` : undefined" @click="hasMore(it) && pick(it)"
              :class="['group flex w-full min-w-0 items-start gap-2 rounded-md text-left', hasMore(it) && 'focus-visible:focus-ring']">
              <span :class="['min-w-0 flex-1 text-[13.5px] leading-[22px] [overflow-wrap:anywhere]', it.done ? 'text-ink-3 line-through decoration-ink-4' : 'font-semibold text-ink']">{{ it.title }}<span v-if="it.done" class="sr-only"> (done)</span></span>
              <span v-if="it.optional" class="shrink-0 text-[11.5px] font-medium leading-[22px] text-ink-4">Optional</span>
              <Icon v-if="hasMore(it)" name="chevron-down" :class="['mt-[3px] !size-4 shrink-0 text-ink-4 transition-transform group-hover:text-ink-2 motion-reduce:transition-none', openId === it.id && 'rotate-180']" />
            </component>
            <!-- Closed steps keep their content in the page at zero height, so opening one slides; inert keeps it out of reach until then.
                 The clip is 4px wider than the text on each side, so the button's focus ring is not cut off. -->
            <div v-if="hasMore(it)" :id="`${uid}-${k}`" :inert="openId !== it.id" :class="['grid transition-[grid-template-rows] duration-200 ease-out motion-reduce:transition-none', openId === it.id ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]']">
              <div class="-mx-1 min-h-0 overflow-hidden px-1">
                <p v-if="it.desc" class="pt-0.5 text-[13px] leading-[19px] text-ink-3 [overflow-wrap:anywhere]">{{ it.desc }}</p>
                <slot name="item" :item="it" />
                <div v-if="!it.done && (it.action || it.to)" class="pb-1.5 pt-2.5"><Btn size="sm" :variant="next === it ? 'primary' : 'secondary'" :to="it.to" data-action @click="emit('action', it)">{{ it.action || 'Open' }}</Btn></div>
                <div v-else class="h-1" />
              </div>
            </div>
          </div>
        </li>
      </ol>
      <div v-if="$slots.footer && listOn" class="border-t border-line px-4 py-3 text-[12.5px] text-ink-3"><slot name="footer" /></div>
    </section>
    <button v-if="floating" ref="launcher" type="button" data-launcher :aria-expanded="shown" :aria-controls="`${uid}-panel`" @click="toggle"
      class="inline-flex h-11 max-w-full items-center gap-2.5 rounded-full border border-line bg-surface pl-2.5 pr-4 text-[13.5px] font-semibold text-ink shadow-lg hover:bg-surface-2 focus-visible:focus-ring dark:border-line-strong dark:hover:bg-surface-3">
      <span v-if="allSet" class="grid size-6 shrink-0 place-items-center rounded-full bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300 [&_svg]:size-3.5" aria-hidden="true"><Icon name="check" /></span>
      <ProgressRing v-else size="sm" :value="pct" aria-hidden="true" />
      <span class="truncate">{{ allSet ? doneTitle : title }}</span>
      <span class="num font-medium text-ink-3">{{ done }}/{{ total }}</span>
    </button>
  </div>
</template>
