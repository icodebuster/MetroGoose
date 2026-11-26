<script setup>
/**
 * Colour field: a swatch button that opens preset colours and the system colour picker, plus a hex text field.
 * <ColorInput v-model="standColour" :presets="['#10A37F', { value: '#E11D48', label: 'Client red' }]" aria-label="Stand colour" />
 * v-model is '#RRGGBB' (upper case), or '' when the field is cleared. Typing accepts RRGGBB, #RRGGBB or the short RGB form;
 * anything else shows the error state and reverts on blur. presets: hex strings or { value, label }. native: false hides the system picker.
 * In the panel: arrow keys move between swatches, Enter picks, Esc closes. aria-label and id go to the hex input.
 */
import { computed, nextTick, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'
import { INPUT_SHELL, shellSize } from './inputBase'
import { usePopover } from './usePopover'
defineOptions({ inheritAttrs: false })
const props = defineProps({
  presets: { type: Array, default: () => ['#10A37F', '#0891B2', '#2563EB', '#4F46E5', '#7C3AED', '#C11574', '#E11D48', '#EA580C', '#D97706', '#65A30D', '#475569', '#101828'] },
  native: { type: Boolean, default: true }, placeholder: { type: String, default: 'RRGGBB' },
  size: String, width: String, disabled: Boolean, readonly: Boolean, error: Boolean,
})
const model = defineModel({ type: String, default: '' })
const uid = useId()

/** '#abc', 'aabbcc', '#AABBCC' -> '#AABBCC'; anything else -> null. */
function norm(h) {
  let s = String(h ?? '').trim().replace(/^#/, '')
  if (/^[0-9a-f]{3}$/i.test(s)) s = [...s].map((c) => c + c).join('')
  return /^[0-9a-f]{6}$/i.test(s) ? '#' + s.toUpperCase() : null
}
const hex = computed(() => norm(model.value) || '')
const text = ref(hex.value.slice(1))
const focused = ref(false)
watch(hex, (h) => { if (!focused.value || norm(text.value) !== h) text.value = h.slice(1) })
// Error while typing only for text that can never become a colour; partial input is judged on blur.
const invalid = computed(() => /[^0-9a-f#]/i.test(text.value) || text.value.replace(/^#/, '').length > 6)

function setHex(h) { const n = norm(h); if (n && n !== model.value) model.value = n }
function onInput(e) {
  text.value = e.target.value.replace(/^#/, '')
  if (text.value.length === 6) setHex(text.value) // a 3-digit value is only taken on blur: it may be the start of 6
}
function onBlur() {
  focused.value = false
  if (!text.value.trim()) { model.value = ''; return }
  const n = norm(text.value)
  if (n) setHex(n)
  text.value = (n || hex.value).slice(1)
}

const swatches = computed(() => props.presets.map((p) => (typeof p === 'object' ? { value: norm(p.value), label: p.label || norm(p.value) } : { value: norm(p), label: norm(p) })).filter((p) => p.value))
// Check mark colour on a swatch: white on dark colours, ink on light ones.
function lum(h) { const [r, g, b] = [1, 3, 5].map((i) => { const c = parseInt(h.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }); return 0.2126 * r + 0.7152 * g + 0.0722 * b }
const markOn = (h) => (lum(h) > 0.4 ? '#101828' : '#FFFFFF')

const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 248, maxHeight: 260, fit: true })
const swatchBtn = ref(null)
const hexInput = ref(null)
const grid = ref(null)
const locked = computed(() => props.disabled || props.readonly)
async function openPanel() {
  if (locked.value) return
  await show()
  ;(grid.value?.querySelector('[aria-pressed="true"]') || grid.value?.querySelector('[data-i="0"]'))?.focus()
}
const toggle = () => (open.value ? hide() : openPanel())
// Esc (handled by usePopover) or a pick closes the panel: put focus back on the swatch rather than losing it to <body>.
watch(open, (o) => { if (!o && panel.value?.contains(document.activeElement)) nextTick(() => swatchBtn.value?.focus()) })
function pick(v) { setHex(v); hide() }
function onPanelKey(e) {
  if (e.key === 'Tab') { e.preventDefault(); hide(); nextTick(() => (e.shiftKey ? swatchBtn : hexInput).value?.focus()); return }
  const i = Number(e.target.dataset?.i)
  if (Number.isNaN(i)) return
  const n = swatches.value.length, cols = 6
  const d = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: cols, ArrowUp: -cols }[e.key]
  const j = d != null ? i + d : e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : null
  if (j == null) return
  e.preventDefault()
  grid.value?.querySelector(`[data-i="${Math.max(0, Math.min(n - 1, j))}"]`)?.focus()
}
const rest = ({ class: _c, style: _s, ...a }) => a
</script>
<template>
  <div ref="trigger" :class="[INPUT_SHELL, shellSize(size), error || invalid ? 'border-red-300 dark:border-red-500/60' : open ? 'border-brand-500 focus-ring' : 'border-line-strong', locked && '!bg-surface-2 text-ink-3 !shadow-none', $attrs.class]"
    :style="[width && { width }, $attrs.style]">
    <button ref="swatchBtn" type="button" :disabled="locked" aria-haspopup="dialog" :aria-expanded="open" :aria-label="hex ? `Choose colour, ${hex} selected` : 'Choose colour'"
      :class="['-ml-1 grid shrink-0 place-items-center rounded-md outline-none focus-visible:focus-ring disabled:cursor-not-allowed', size === 'sm' ? 'size-6' : 'size-7']" @click="toggle">
      <span :class="['rounded-[5px] border', size === 'sm' ? 'size-[18px]' : 'size-5', hex ? 'border-black/10 dark:border-white/20' : 'border-dashed border-line-strong bg-surface-2']" :style="hex ? { background: hex } : undefined" />
    </button>
    <span class="-mr-1.5 text-[13.5px] text-ink-4" aria-hidden="true">#</span>
    <input v-bind="rest($attrs)" ref="hexInput" :id="$attrs.id || uid" :value="text" type="text" maxlength="7" autocomplete="off" spellcheck="false" autocapitalize="characters"
      :placeholder="placeholder" :disabled="disabled" :readonly="readonly" :aria-invalid="error || invalid || undefined"
      class="num min-w-0 flex-1 bg-transparent uppercase outline-none placeholder:normal-case placeholder:text-ink-4"
      @focus="focused = true" @input="onInput" @blur="onBlur" @keydown.enter="onBlur(); focused = true" />
  </div>
  <Teleport to="body">
    <Transition enter-from-class="opacity-0 -translate-y-1" enter-active-class="transition duration-150 ease-out" leave-to-class="opacity-0" leave-active-class="transition duration-100">
      <div v-if="open" ref="panel" :style="style" role="dialog" aria-label="Choose a colour" class="z-[80] w-[248px] overflow-hidden rounded-xl border border-line bg-surface shadow-lg" @keydown="onPanelKey">
        <div class="p-3">
          <div class="mb-2 text-[11.5px] font-semibold text-ink-3">Presets</div>
          <div ref="grid" class="grid grid-cols-6 gap-1.5">
            <button v-for="(p, i) in swatches" :key="p.value + i" type="button" :data-i="i" :title="p.label" :aria-label="p.label" :aria-pressed="p.value === hex"
              class="grid size-8 place-items-center rounded-md border border-black/10 outline-none transition-transform hover:scale-110 focus-visible:focus-ring dark:border-white/15"
              :style="{ background: p.value }" @click="pick(p.value)">
              <Icon v-if="p.value === hex" name="check" class="!size-4 [stroke-width:2.5]" :style="{ color: markOn(p.value) }" />
            </button>
          </div>
        </div>
        <div v-if="native" class="flex items-center gap-2.5 border-t border-line px-3 py-2.5">
          <label class="relative grid size-8 shrink-0 cursor-pointer place-items-center overflow-hidden rounded-md border border-line-strong bg-surface-2 text-ink-3 hover:text-ink focus-within:focus-ring [&_svg]:size-4">
            <Icon name="palette" />
            <input type="color" :value="hex || '#10A37F'" class="absolute inset-0 size-full cursor-pointer opacity-0" aria-label="Custom colour" @input="(e) => setHex(e.target.value)" />
          </label>
          <div class="min-w-0 flex-1 leading-[17px]">
            <div class="text-[13px] font-semibold text-ink-2">Custom colour</div>
            <div class="text-[12px] text-ink-3">Open the system picker</div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
