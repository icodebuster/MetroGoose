<script setup>
/** Full-page error/empty state. <ErrorState code="410" title="..." text="..."><template #actions>...</template></ErrorState> */
import Btn from './Btn.vue'
defineProps({ code: String, title: String, text: String, refText: String })
</script>
<template>
  <div class="grid min-h-[calc(var(--vh)-180px)] place-items-center text-center">
    <div>
      <span class="inline-block rounded-full border border-brand-100 bg-brand-50 px-3 py-1 text-[13px] font-bold tracking-[0.08em] text-brand-600">{{ code || 'ERROR' }}</span>
      <h1 class="mb-2 mt-4 text-[30px] font-semibold leading-[38px] tracking-[-0.02em]">{{ title }}</h1>
      <p class="mx-auto max-w-[480px] text-[15px] leading-[23px] text-ink-3"><slot>{{ text }}</slot></p>
      <div class="mt-6 flex justify-center gap-2.5">
        <slot name="actions"><Btn icon="arrow-left" href="javascript:history.back()">Go back</Btn><Btn variant="primary" to="/pipeline">Go to Pipeline</Btn></slot>
      </div>
      <div v-if="refText" class="mt-7 text-[12.5px] text-ink-4">{{ refText }}</div>
    </div>
  </div>
</template>
