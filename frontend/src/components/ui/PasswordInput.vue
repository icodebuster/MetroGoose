<script setup>
/**
 * Password field with a show / hide toggle and a caps lock hint.
 * <PasswordInput v-model="pw" autocomplete="new-password" strength rules :min-length="12" aria-label="New password" />
 * strength: 4-segment meter labelled Weak / Fair / Good / Strong. rules: checklist (length, number, uppercase, symbol) that ticks as you type.
 * Emits `strength` with the score (0 empty, 1 weak ... 4 strong) on mount and whenever it changes.
 * aria-label, id, name and autocomplete (default current-password) go to the input; class and style to the wrapper.
 */
import { computed, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { tone } from '@/lib/tones'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  placeholder: String, size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
  strength: Boolean, rules: Boolean, minLength: { type: Number, default: 12 },
})
const model = defineModel({ type: String, default: '' })
const emit = defineEmits(['strength'])
const uid = useId()
const show = ref(false)
const caps = ref(false)
const val = computed(() => model.value || '')

const checks = computed(() => [
  { key: 'length', label: `At least ${props.minLength} characters`, ok: val.value.length >= props.minLength },
  { key: 'number', label: 'A number', ok: /\d/.test(val.value) },
  { key: 'upper', label: 'An uppercase letter', ok: /[A-Z]/.test(val.value) },
  { key: 'symbol', label: 'A symbol, like ! # or @', ok: /[^A-Za-z0-9\s]/.test(val.value) },
])
// A quick estimate, not a real entropy check: length and character variety, with common patterns capped at Weak.
const score = computed(() => {
  const v = val.value
  if (!v) return 0
  let s = 0
  if (v.length >= 8) s++
  if (v.length >= props.minLength) s++
  if (v.length >= props.minLength + 4) s++
  if (/[a-z]/.test(v) && /[A-Z]/.test(v)) s++
  if (/\d/.test(v)) s++
  if (/[^A-Za-z0-9]/.test(v)) s++
  if (/^(.)\1+$/.test(v) || /password|qwerty|letmein|123456|abcdef/i.test(v)) s = 0
  return s <= 2 ? 1 : s === 3 ? 2 : s === 4 ? 3 : 4
})
watch(score, (s) => emit('strength', s), { immediate: true })
const LEVELS = [null, { label: 'Weak', tone: 'red' }, { label: 'Fair', tone: 'amber' }, { label: 'Good', tone: 'blue' }, { label: 'Strong', tone: 'green' }]
const level = computed(() => LEVELS[score.value])

function onKey(e) { if (e.getModifierState) caps.value = e.getModifierState('CapsLock') }
const locked = computed(() => props.disabled || props.readonly)
const describedBy = computed(() => [props.strength && `${uid}-meter`, props.rules && `${uid}-rules`, caps.value && `${uid}-caps`].filter(Boolean).join(' '))
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <div :class="['min-w-0', $attrs.class]" :style="[width && { width }, $attrs.style]">
    <div :class="[INPUT_SHELL, shellSize(size), error ? 'border-red-300 dark:border-red-500/60' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none']">
      <Icon name="lock" />
      <input autocomplete="current-password" v-bind="rest($attrs)" :id="$attrs.id || uid" v-model="model" :type="show ? 'text' : 'password'"
        :placeholder="placeholder" :disabled="disabled" :readonly="readonly" :aria-invalid="error || undefined"
        :aria-describedby="[$attrs['aria-describedby'], describedBy].filter(Boolean).join(' ') || undefined"
        spellcheck="false" autocapitalize="off" class="min-w-0 flex-1 bg-transparent outline-none placeholder:text-ink-4"
        @keydown="onKey" @keyup="onKey" @blur="caps = false" />
      <button type="button" :disabled="disabled" :aria-label="show ? 'Hide password' : 'Show password'" :title="show ? 'Hide password' : 'Show password'"
        :aria-pressed="show" :aria-controls="$attrs.id || uid" @mousedown.prevent @click="show = !show"
        :class="['-mr-1.5 grid shrink-0 place-items-center rounded-md text-ink-4 hover:bg-surface-3 hover:text-ink focus-visible:focus-ring disabled:pointer-events-none [&_svg]:!text-current', size === 'sm' ? 'size-6' : 'size-7']">
        <Icon :name="show ? 'eye-off' : 'eye'" />
      </button>
    </div>

    <p v-if="caps" :id="`${uid}-caps`" role="status" class="mt-1.5 flex items-center gap-1.5 text-[12.5px] font-medium text-amber-700 dark:text-amber-300 [&_svg]:size-3.5">
      <Icon name="alert-triangle" />Caps lock is on
    </p>

    <div v-if="strength" :id="`${uid}-meter`" class="mt-2 flex items-center gap-3">
      <div class="flex flex-1 gap-1" aria-hidden="true">
        <span v-for="n in 4" :key="n" :class="['h-1 flex-1 rounded-full transition-colors', level && n <= score ? tone(level.tone).bar : 'bg-line dark:bg-line-strong']" />
      </div>
      <span class="w-[86px] shrink-0 text-right text-[12px] font-semibold" aria-live="polite">
        <span class="sr-only">Password strength: </span>
        <span v-if="level" :class="tone(level.tone).text">{{ level.label }}</span>
        <span v-else class="font-medium text-ink-4"><span class="sr-only">none</span><span aria-hidden="true">Strength</span></span>
      </span>
    </div>

    <ul v-if="rules" :id="`${uid}-rules`" class="mt-2.5 grid gap-x-4 gap-y-1.5 text-[12.5px] sm:grid-cols-2" aria-label="Password rules">
      <li v-for="r in checks" :key="r.key" :class="['flex items-center gap-1.5 transition-colors', r.ok ? 'text-emerald-700 dark:text-emerald-300' : 'text-ink-3']">
        <span :class="['grid size-4 shrink-0 place-items-center rounded-full border transition-colors [&_svg]:size-2.5', r.ok ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-line-strong']">
          <Icon v-if="r.ok" name="check" class="[stroke-width:3]" />
        </span>
        <span class="sr-only">{{ r.ok ? 'Done:' : 'Not yet:' }}</span>{{ r.label }}
      </li>
    </ul>
  </div>
</template>
