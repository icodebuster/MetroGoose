<script setup>
/**
 * Shows HTML written with RichTextEditor, styled the same way and safe to render.
 * <RichTextView :html="template.body" />
 * <RichTextView :html="template.body" :values="{ contact_first_name: 'Sam', quote_number: 'Q20057.01_01' }" />
 * html: the editor's output. It is sanitised again here, so it is safe even when it comes from somewhere else.
 * values: sample values for the placeholder tokens. A token with a value shows that value, highlighted; the others stay as chips.
 * empty-text: shown when there is no content. clamp: limits the view to that many lines (a preview in a list).
 */
import { computed } from 'vue'
import { RICH_TEXT, fillTokens, htmlToText } from '@/lib/richtext'
const props = defineProps({
  html: { type: String, default: '' },
  values: Object,
  emptyText: { type: String, default: 'Nothing written yet' },
  clamp: Number,
})
const out = computed(() => fillTokens(props.html, props.values || {}))
const empty = computed(() => !htmlToText(out.value) && !/data-token/.test(out.value))
</script>
<template>
  <p v-if="empty" class="text-[13.5px] text-ink-4">{{ emptyText }}</p>
  <!-- v-html is safe here: fillTokens runs the string through sanitizeHtml (lib/richtext) first. -->
  <div v-else :class="[RICH_TEXT, clamp && 'overflow-hidden [-webkit-box-orient:vertical] [display:-webkit-box]']" :style="clamp && { WebkitLineClamp: clamp }" v-html="out" />
</template>
