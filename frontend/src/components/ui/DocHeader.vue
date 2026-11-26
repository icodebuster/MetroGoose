<script setup>
/**
 * The header of a printed document: logo, title and a line under it on the left, the print facts on the right.
 * <DocHeader title="Packing list" sub="1001 Spring launch · MCEC">
 *   <template #right>Printed <b>12 Mar 2026</b><br />By Morgan Lee<br />38 items</template>
 * </DocHeader>
 * title, sub: plain text. The slots take markup instead: #title, default (the line under the title), #right and #logo.
 *   In #right, text is muted and anything in <b> is inked; a QrCode or a Barcode sits there well.
 * brand: the name beside the default mark (default "MetroGoose"). #logo replaces the mark and the name, for a client's logo.
 * Made for a PrintPaper sheet. A heavy rule closes it, so the facts grid (DocMeta) or the first table follows directly.
 */
import Icon from './Icon.vue'
defineProps({ title: String, sub: String, brand: { type: String, default: 'MetroGoose' } })
</script>
<template>
  <header class="mb-5 flex items-start gap-6 border-b-2 border-ink pb-[18px] text-ink">
    <div class="min-w-0">
      <slot name="logo">
        <div class="flex items-center gap-2 text-[15px] font-bold tracking-[-0.01em]">
          <span class="grid size-[26px] place-items-center rounded-[7px] bg-nav text-brand-300 [print-color-adjust:exact] [&_svg]:size-[15px]"><Icon name="x" /></span>{{ brand }}
        </div>
      </slot>
      <h1 class="mb-0.5 mt-2.5 text-2xl font-semibold leading-[30px] tracking-[-0.02em]"><slot name="title">{{ title }}</slot></h1>
      <slot><div v-if="sub" class="text-ink-3">{{ sub }}</div></slot>
    </div>
    <div v-if="$slots.right" class="ml-auto shrink-0 text-right text-[12.5px] leading-[19px] text-ink-3 [&_b]:font-semibold [&_b]:text-ink"><slot name="right" /></div>
  </header>
</template>
