<script setup>
/**
 * <RadioCards v-model="type" :options="[{ value:'agency', label:'Design agency', desc:'Bills on behalf of a brand', icon:'briefcase' }]" :cols="3" />
 * options may be plain strings.
 */
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
import Radio from './Radio.vue'
const props = defineProps({ options: { type: Array, required: true }, value: [String, Number], cols: Number })
const model = defineModel({ type: [String, Number] })
const cur = ref(model.value ?? props.value)
watch(() => props.value, (v) => (cur.value = v))
watch(model, (v) => { if (v !== undefined) cur.value = v })
const opts = computed(() => props.options.map((o) => (typeof o === 'string' ? { value: o, label: o } : { value: o.value ?? o.label, ...o })))
const pick = (v) => { cur.value = v; model.value = v }
</script>
<template>
  <div class="grid gap-2.5" :style="{ gridTemplateColumns: `repeat(${cols || Math.min(opts.length, 3)}, minmax(0, 1fr))` }">
    <button v-for="o in opts" :key="o.value" type="button" role="radio" :aria-checked="cur === o.value" @click="pick(o.value)"
      :class="['flex items-start gap-2.5 rounded-[10px] border px-3.5 py-3 text-left transition-colors',
        cur === o.value ? 'border-brand-500 bg-brand-50 shadow-[inset_0_0_0_1px_var(--color-brand-500)]' : 'border-line-strong bg-surface hover:border-ink-4']">
      <span v-if="o.icon" :class="['grid size-8 shrink-0 place-items-center rounded-lg [&_svg]:size-4', cur === o.value ? 'bg-surface text-brand-600' : 'bg-surface-3 text-ink-2']"><Icon :name="o.icon" /></span>
      <Radio v-else :checked="cur === o.value" class="mt-0.5" />
      <span class="min-w-0">
        <span class="block text-[13.5px] font-semibold text-ink">{{ o.label }}</span>
        <span v-if="o.desc" class="mt-0.5 block text-[12.5px] leading-[17px] text-ink-3">{{ o.desc }}</span>
      </span>
    </button>
  </div>
</template>
