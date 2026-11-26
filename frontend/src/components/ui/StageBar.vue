<script setup>
/**
 * Chevron stage bar: where a record sits in a fixed sequence (lead stages, quote status, work order progress).
 * <StageBar v-model="lead.stage" :stages="['New', 'Qualifying', 'Quoting', 'Proposal', 'Negotiation', 'Won']" />
 * stages: strings or [{ key, label }]. v-model: key of the current stage. Stages before it are done (check), it is filled, later ones are muted.
 * Clicking a stage moves the v-model there. Listen to @pick to decide yourself (confirm first, open a form): the bar then
 * waits for you to set the v-model. readonly: no clicks. lost: the current stage turns red (lost or disqualified at this stage).
 * When the stages do not fit (a phone, a narrow card) it collapses to a segmented line with "Stage 3 of 6: Quoting"; compact forces that.
 * label: accessible name of the bar (default "Stage").
 */
import { computed, getCurrentInstance, onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ stages: { type: Array, required: true }, readonly: Boolean, lost: Boolean, compact: Boolean, label: { type: String, default: 'Stage' } })
const model = defineModel({ type: [String, Number] })
const emit = defineEmits(['pick'])
const inst = getCurrentInstance()
const hasPick = () => !!inst?.vnode?.props?.onPick

const items = computed(() => props.stages.map((s) => (s && typeof s === 'object' ? { key: s.key ?? s.label, label: String(s.label ?? s.key) } : { key: s, label: String(s) })))
const idx = computed(() => items.value.findIndex((s) => s.key === model.value))
const state = (k) => (idx.value < 0 ? 'upcoming' : k < idx.value ? 'done' : k === idx.value ? (props.lost ? 'lost' : 'current') : 'upcoming')
const SAY = { done: 'done', current: 'current stage', lost: 'lost at this stage', upcoming: 'not reached' }
function go(s, k) {
  if (props.readonly || k === idx.value) return
  if (hasPick()) emit('pick', s.key)
  else model.value = s.key
}

// A chevron needs about 104px for a short label: below that the bar collapses instead of clipping its labels.
const MIN = 104
const root = ref(null)
const narrow = ref(false)
let ro = null
onMounted(() => {
  if (typeof ResizeObserver === 'undefined' || !root.value) return
  ro = new ResizeObserver(([e]) => { narrow.value = e.contentRect.width < items.value.length * MIN })
  ro.observe(root.value)
})
onBeforeUnmount(() => ro?.disconnect())
const collapsed = computed(() => props.compact || narrow.value)

const CLIP = {
  first: 'polygon(0 0, calc(100% - 12px) 0, 100% 50%, calc(100% - 12px) 100%, 0 100%)',
  mid: 'polygon(0 0, calc(100% - 12px) 0, 100% 50%, calc(100% - 12px) 100%, 0 100%, 12px 50%)',
  last: 'polygon(0 0, 100% 0, 100% 100%, 0 100%, 12px 50%)',
}
const clip = (k) => (items.value.length === 1 ? undefined : k === 0 ? CLIP.first : k === items.value.length - 1 ? CLIP.last : CLIP.mid)
const FILL = { done: 'bg-brand-50 text-brand-700', current: 'bg-brand-500 text-on-brand', lost: 'bg-red-600 text-white', upcoming: 'bg-surface-3 text-ink-3' }
const HOVER = { done: 'hover:bg-brand-100', upcoming: 'hover:bg-line hover:text-ink-2 dark:hover:bg-line-strong' }
const LINE = { done: 'bg-brand-200', current: 'bg-brand-500', lost: 'bg-red-600', upcoming: 'bg-surface-3 dark:bg-line-strong' }
</script>
<template>
  <nav ref="root" :aria-label="label" class="w-full min-w-0">
    <ol v-if="!collapsed" class="flex gap-1">
      <li v-for="(s, k) in items" :key="s.key" class="flex min-w-0 flex-1">
        <component :is="readonly ? 'span' : 'button'" :type="readonly ? undefined : 'button'" :style="{ clipPath: clip(k) }"
          :aria-current="k === idx ? 'step' : undefined" :aria-label="`${s.label}, ${SAY[state(k)]}`" :title="readonly || k === idx ? s.label : `Move to ${s.label}`" @click="go(s, k)"
          :class="['flex h-[38px] w-full min-w-0 items-center justify-center gap-1.5 text-[12.5px] font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ink',
            k === 0 ? 'rounded-l-lg pl-3.5 pr-3.5' : 'pl-5 pr-3.5', k === items.length - 1 && 'rounded-r-lg', FILL[state(k)], !readonly && k !== idx && HOVER[state(k)], (readonly || k === idx) && 'cursor-default']">
          <Icon v-if="state(k) === 'done'" name="check" class="!size-3.5" />
          <Icon v-else-if="state(k) === 'lost'" name="x" class="!size-3.5" />
          <span class="truncate">{{ s.label }}</span>
        </component>
      </li>
    </ol>

    <div v-else>
      <ol class="flex gap-1">
        <li v-for="(s, k) in items" :key="s.key" class="flex min-w-0 flex-1">
          <component :is="readonly ? 'span' : 'button'" :type="readonly ? undefined : 'button'" :aria-current="k === idx ? 'step' : undefined"
            :aria-label="`${s.label}, ${SAY[state(k)]}`" :title="readonly || k === idx ? s.label : `Move to ${s.label}`" @click="go(s, k)"
            :class="['group flex h-6 w-full items-center rounded focus-visible:focus-ring', (readonly || k === idx) && 'cursor-default']">
            <i :class="['block w-full rounded-full transition-all', LINE[state(k)], k === idx ? 'h-2' : 'h-1.5', !readonly && k !== idx && 'group-hover:h-2']" />
          </component>
        </li>
      </ol>
      <p class="mt-1 text-[13px] text-ink-3" aria-hidden="true">
        <template v-if="idx >= 0">Stage {{ idx + 1 }} of {{ items.length }}: <b :class="['font-semibold', lost ? 'text-red-700 dark:text-red-300' : 'text-ink']">{{ items[idx].label }}</b><template v-if="lost"> (lost)</template></template>
        <template v-else>Not started, {{ items.length }} stages</template>
      </p>
    </div>
  </nav>
</template>
