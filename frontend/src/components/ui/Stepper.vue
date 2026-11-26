<script setup>
/**
 * Wizard progress. <Stepper v-model="step" :items="[{ key: 'details', label: 'Details', sub: 'Name and division' }, ...]" linear />
 * v-model: key of the current step. Clicking a step moves there.
 * States: steps before the furthest step reached are complete, the v-model step is current, later ones upcoming.
 * An item with `error: true` shows the error state; `complete: true` forces complete (non-linear flows).
 * linear: only steps already reached can be clicked, so nobody skips ahead (Next buttons still move forward).
 * orientation: horizontal (default) | vertical. Horizontal collapses to numbered dots and "Step 2 of 4: Details"
 * when its container is under 576px wide, or always with `compact`.
 * Vertical: the #content slot renders under each step ({ item, index, state }), e.g. the form of the current step.
 * Exposes reset(): forget the steps reached, for a wizard that starts again (ref="stepper", stepper.value.reset()).
 */
import { computed, nextTick, ref, watch } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({
  items: { type: Array, required: true },
  orientation: { type: String, default: 'horizontal' },
  linear: Boolean,
  compact: Boolean,
})
const model = defineModel({ type: [String, Number] })
const cur = computed(() => Math.max(0, props.items.findIndex((s) => s.key === model.value)))
const reached = ref(cur.value)
watch(cur, (i) => { if (i > reached.value) reached.value = i })
watch(() => props.items, () => { reached.value = Math.min(reached.value, props.items.length - 1) })

const state = (s, i) => (s.error ? 'error' : i === cur.value ? 'current' : s.complete || i < reached.value ? 'complete' : 'upcoming')
const steps = computed(() => props.items.map((s, i) => ({ ...s, i, state: state(s, i), clickable: !s.disabled && i !== cur.value && (!props.linear || i <= reached.value || s.complete) })))
const current = computed(() => steps.value[cur.value])
const go = (s) => { if (s.clickable) model.value = s.key }
// Runs after the parent's v-model change has arrived, so it can be called right after setting the step.
defineExpose({ reset: () => { reached.value = 0; nextTick(() => { reached.value = cur.value }) } })

const DOT = {
  complete: 'border-brand-500 bg-brand-500 text-on-brand',
  current: 'border-brand-500 bg-surface text-brand-700 ring-4 ring-brand-500/15',
  upcoming: 'border-line-strong bg-surface text-ink-3',
  error: 'border-red-500 bg-red-50 text-red-700 dark:bg-red-500/15 dark:text-red-300',
}
const LABEL = { complete: 'text-ink', current: 'text-ink', upcoming: 'text-ink-3', error: 'text-red-700 dark:text-red-300' }
const SAY = { complete: 'complete', current: 'current step', upcoming: 'not started', error: 'needs attention' }
const line = (s) => (s.state === 'complete' || (s.i < reached.value && s.state !== 'error') ? 'bg-brand-500' : 'bg-line')
</script>
<template>
  <!-- Horizontal -->
  <nav v-if="orientation !== 'vertical'" aria-label="Progress" class="@container w-full min-w-0">
    <ol :class="['flex items-center', compact ? 'gap-2' : 'gap-2 @xl:gap-3']">
      <li v-for="s in steps" :key="s.key" :class="['flex min-w-0 items-center', s.i < steps.length - 1 ? 'flex-1' : 'shrink-0', compact ? 'gap-2' : 'gap-2 @xl:gap-3']">
        <button type="button" :disabled="!s.clickable" :aria-current="s.state === 'current' ? 'step' : undefined" @click="go(s)"
          :class="['group flex min-w-0 items-center gap-2.5 rounded-lg text-left focus-visible:focus-ring', s.state === 'current' && 'cursor-default']">
          <span :class="['grid size-8 shrink-0 place-items-center rounded-full border-[1.5px] text-[13px] font-semibold transition-colors [&_svg]:size-4', DOT[s.state], s.clickable && 'group-hover:border-brand-600']">
            <Icon v-if="s.state === 'complete'" name="check" />
            <Icon v-else-if="s.state === 'error'" name="alert-circle" />
            <template v-else>{{ s.i + 1 }}</template>
          </span>
          <span :class="['min-w-0', compact ? 'sr-only' : 'sr-only @xl:not-sr-only @xl:block']">
            <span :class="['block truncate text-[13.5px] font-semibold leading-5', LABEL[s.state], s.clickable && 'group-hover:text-brand-700']">{{ s.label }}</span>
            <span v-if="s.sub" class="block truncate text-[12px] leading-4 text-ink-3">{{ s.sub }}</span>
            <span class="sr-only">, {{ SAY[s.state] }}</span>
          </span>
        </button>
        <span v-if="s.i < steps.length - 1" aria-hidden="true" :class="['h-0.5 min-w-3 flex-1 rounded-full transition-colors', line(s)]" />
      </li>
    </ol>
    <p v-if="current" aria-hidden="true" :class="['mt-3 text-[13px] text-ink-3', !compact && '@xl:hidden']">
      Step {{ current.i + 1 }} of {{ steps.length }}: <b :class="['font-semibold', current.state === 'error' ? 'text-red-700 dark:text-red-300' : 'text-ink']">{{ current.label }}</b>
    </p>
  </nav>

  <!-- Vertical -->
  <nav v-else aria-label="Progress" class="w-full min-w-0">
    <ol class="flex flex-col">
      <li v-for="s in steps" :key="s.key" class="flex gap-3">
        <div class="flex flex-col items-center">
          <button type="button" :disabled="!s.clickable" :aria-current="s.state === 'current' ? 'step' : undefined" :aria-label="`${s.label}, ${SAY[s.state]}`" @click="go(s)"
            :class="['grid size-8 shrink-0 place-items-center rounded-full border-[1.5px] text-[13px] font-semibold transition-colors focus-visible:focus-ring [&_svg]:size-4', DOT[s.state], s.clickable && 'hover:border-brand-600', s.state === 'current' && 'cursor-default']">
            <Icon v-if="s.state === 'complete'" name="check" />
            <Icon v-else-if="s.state === 'error'" name="alert-circle" />
            <template v-else>{{ s.i + 1 }}</template>
          </button>
          <span v-if="s.i < steps.length - 1" aria-hidden="true" :class="['my-1 min-h-4 w-0.5 flex-1 rounded-full transition-colors', line(s)]" />
        </div>
        <div :class="['min-w-0 flex-1', s.i < steps.length - 1 ? 'pb-5' : '']">
          <button type="button" tabindex="-1" :disabled="!s.clickable" @click="go(s)" :class="['block max-w-full pt-1.5 text-left', s.state === 'current' && 'cursor-default']">
            <span :class="['block text-[13.5px] font-semibold leading-5', LABEL[s.state], s.clickable && 'hover:text-brand-700']">{{ s.label }}</span>
            <span v-if="s.sub" class="block text-[12.5px] leading-[18px] text-ink-3">{{ s.sub }}</span>
          </button>
          <div v-if="$slots.content" class="mt-2 empty:hidden"><slot name="content" :item="s" :index="s.i" :state="s.state" /></div>
        </div>
      </li>
    </ol>
  </nav>
</template>
