<script setup>
/**
 * The screen after something finishes, or while it runs: "Quote sent", "Payment failed", "Import running".
 * <ResultState status="success" title="Quote sent" :details="[['Quote', 'Q20057.01_01'], ['Total', '$48,620']]"
 *   :steps="['Morgan gets an email with a link.', 'You are told when she opens it.']">Sent to Morgan Lee.
 *   <template #actions><Btn variant="primary">View quote</Btn><Btn>Back to pipeline</Btn></template></ResultState>
 * status: success (default) | error | warning | info | pending (a spinner instead of an icon).
 * icon: replaces the status icon and keeps its colour.
 * details: [[label, value]], for reference numbers and the facts worth keeping.
 * steps: what happens next, as a short numbered list under steps-title.
 * size: page (centred in the height of the screen) | card (default: centred in a card or panel) |
 * inline (one row: icon, text, actions on the right).
 * Slots: default (the text under the title), #actions (a primary and a secondary button).
 * Use it for the outcome of something the user just did. A list with nothing in it is EmptyState, and a page
 * that cannot be shown (404, 403) is ErrorState.
 * The icon pops in and the text eases up when it appears and when the status changes. Reduced motion shows
 * them at once. It is announced politely (role status); error and warning interrupt (role alert).
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import Spinner from './Spinner.vue'
const props = defineProps({
  status: { type: String, default: 'success' },
  title: String,
  icon: String,
  details: { type: Array, default: () => [] },
  steps: { type: Array, default: () => [] },
  stepsTitle: { type: String, default: 'What happens next' },
  size: { type: String, default: 'card' },
})
const S = {
  success: { icon: 'check', tile: 'bg-emerald-100 text-emerald-700 ring-emerald-50 dark:bg-emerald-500/20 dark:text-emerald-300 dark:ring-emerald-500/10' },
  error: { icon: 'x', tile: 'bg-red-100 text-red-700 ring-red-50 dark:bg-red-500/20 dark:text-red-300 dark:ring-red-500/10' },
  warning: { icon: 'alert-triangle', tile: 'bg-amber-100 text-amber-700 ring-amber-50 dark:bg-amber-500/20 dark:text-amber-300 dark:ring-amber-500/10' },
  info: { icon: 'info', tile: 'bg-blue-100 text-blue-700 ring-blue-50 dark:bg-blue-500/20 dark:text-blue-300 dark:ring-blue-500/10' },
  pending: { icon: 'loader', tile: 'bg-brand-100 text-brand-700 ring-brand-50' },
}
const s = computed(() => S[props.status] || S.info)
const ic = computed(() => props.icon || s.value.icon)
const busy = computed(() => props.status === 'pending' && !props.icon)
const role = computed(() => (props.status === 'error' || props.status === 'warning' ? 'alert' : 'status'))
const page = computed(() => props.size === 'page')
const rows = computed(() => (props.details || []).filter((d) => Array.isArray(d) && d.length))
const POP = 'transition duration-300 ease-[cubic-bezier(.34,1.56,.64,1)] motion-reduce:transition-none'
const RISE = 'transition duration-300 delay-75 ease-out motion-reduce:transition-none'
</script>
<template>
  <div v-if="size === 'inline'" :role="role" :data-status="status" class="flex min-w-0 items-start gap-3 text-left">
    <Transition appear mode="out-in" enter-from-class="scale-50 opacity-0" :enter-active-class="POP">
      <div :key="status" :class="['grid size-9 shrink-0 place-items-center rounded-full [&_svg]:size-[18px]', s.tile]">
        <Spinner v-if="busy" tone="current" size="sm" /><Icon v-else :name="ic" />
      </div>
    </Transition>
    <div class="flex min-w-0 flex-1 flex-wrap items-start gap-x-4 gap-y-2.5">
      <div class="min-w-0 flex-1 basis-[220px]">
        <h3 v-if="title" class="text-[14px] font-semibold leading-5 text-ink [overflow-wrap:anywhere]">{{ title }}</h3>
        <div v-if="$slots.default" class="mt-0.5 text-[13px] leading-[19px] text-ink-3"><slot /></div>
        <dl v-if="rows.length" class="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5 text-[12.5px] leading-[18px]">
          <div v-for="([l, v], i) in rows" :key="i" class="min-w-0"><dt class="inline text-ink-3">{{ l }}: </dt><dd class="num inline font-medium text-ink-2 [overflow-wrap:anywhere]">{{ v }}</dd></div>
        </dl>
        <template v-if="steps.length">
          <div class="mt-2 text-[12.5px] font-semibold text-ink-2">{{ stepsTitle }}</div>
          <ol class="mt-0.5 list-decimal pl-[18px] text-[12.5px] leading-[19px] text-ink-3 marker:text-ink-4">
            <li v-for="(st, i) in steps" :key="i" class="pl-0.5">{{ st }}</li>
          </ol>
        </template>
      </div>
      <div v-if="$slots.actions" class="flex max-w-full flex-wrap items-center gap-2"><slot name="actions" /></div>
    </div>
  </div>

  <div v-else :role="role" :data-status="status" :class="['min-w-0 text-center', page ? 'grid min-h-[calc(var(--vh)-180px)] place-items-center px-4 py-10' : 'px-5 py-9']">
    <div :class="['mx-auto w-full', page ? 'max-w-[520px]' : 'max-w-[460px]']">
      <Transition appear mode="out-in" enter-from-class="scale-50 opacity-0" :enter-active-class="POP">
        <div :key="status" :class="['mx-auto grid place-items-center rounded-full ring-8', page ? 'size-16 [&_svg]:size-8' : 'size-12 [&_svg]:size-6', s.tile]">
          <Spinner v-if="busy" tone="current" :size="page ? 'lg' : 'md'" /><Icon v-else :name="ic" />
        </div>
      </Transition>
      <Transition appear mode="out-in" enter-from-class="translate-y-1.5 opacity-0" :enter-active-class="RISE">
        <div :key="status">
          <component :is="page ? 'h1' : 'h3'" v-if="title" :class="['font-semibold text-ink [overflow-wrap:anywhere]', page ? 'mt-6 text-[24px] leading-8 tracking-[-0.02em] sm:text-[28px] sm:leading-9' : 'mt-5 text-[17px] leading-6 tracking-[-0.01em]']">{{ title }}</component>
          <div v-if="$slots.default" :class="['mx-auto text-ink-3', page ? 'mt-2 max-w-[480px] text-[15px] leading-[23px]' : 'mt-1.5 max-w-[420px] text-[13.5px] leading-5']"><slot /></div>
          <dl v-if="rows.length" class="mx-auto mt-5 max-w-[420px] divide-y divide-line rounded-xl border border-line bg-surface-2 text-left text-[13px] leading-5">
            <div v-for="([l, v], i) in rows" :key="i" class="flex items-baseline justify-between gap-4 px-3.5 py-2">
              <dt class="shrink-0 text-ink-3">{{ l }}</dt><dd class="num min-w-0 text-right font-medium text-ink [overflow-wrap:anywhere]">{{ v }}</dd>
            </div>
          </dl>
          <div v-if="steps.length" class="mx-auto mt-5 max-w-[420px] text-left">
            <div class="eyebrow">{{ stepsTitle }}</div>
            <ol role="list" class="mt-2 flex flex-col gap-2">
              <li v-for="(st, i) in steps" :key="i" class="flex items-start gap-2.5 text-[13.5px] leading-5 text-ink-2">
                <span aria-hidden="true" class="num mt-px grid size-[18px] shrink-0 place-items-center rounded-full bg-surface-3 text-[11px] font-semibold text-ink-3">{{ i + 1 }}</span><span class="min-w-0">{{ st }}</span>
              </li>
            </ol>
          </div>
          <div v-if="$slots.actions" class="mt-6 flex flex-wrap justify-center gap-2"><slot name="actions" /></div>
        </div>
      </Transition>
    </div>
  </div>
</template>
