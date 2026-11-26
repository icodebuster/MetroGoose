<script setup>
/**
 * File type tile: the extension on a tinted square, so a list of files can be scanned by kind.
 * <FileIcon name="Stand A12 render.pdf" />   <FileIcon type="dwg" size="lg" />
 * Pass the file `name` (the extension is read from it) or a `type`. Kinds and their colours:
 * pdf red · images (png jpg gif webp svg heic) violet · drawings (dwg dxf skp) blue · artwork (ai psd eps indd) orange ·
 * sheets (xls xlsx csv) green · documents (doc docx txt) teal · slides (ppt pptx) amber · anything else gray.
 * size: sm (28px) | md (34px, default) | lg (44px). The tile shows the real extension, up to 4 letters ("FILE" when there is none).
 */
import { computed } from 'vue'
import { tone as toneOf } from '@/lib/tones'
const props = defineProps({ name: String, type: String, size: { type: String, default: 'md' } })
const KIND = {
  pdf: 'pdf', img: 'img', png: 'img', jpg: 'img', jpeg: 'img', gif: 'img', webp: 'img', svg: 'img', heic: 'img', tif: 'img', tiff: 'img',
  dwg: 'dwg', dxf: 'dwg', skp: 'dwg', step: 'dwg', ai: 'ai', psd: 'ai', eps: 'ai', indd: 'ai',
  xls: 'xls', xlsx: 'xls', csv: 'xls', doc: 'doc', docx: 'doc', txt: 'doc', rtf: 'doc', md: 'doc', ppt: 'ppt', pptx: 'ppt', key: 'ppt',
}
const TONE = { pdf: 'red', img: 'violet', dwg: 'blue', ai: 'orange', xls: 'green', doc: 'teal', ppt: 'amber', other: 'gray' }
const LABEL = { pdf: 'PDF document', img: 'Image', dwg: 'Drawing', ai: 'Artwork', xls: 'Spreadsheet', doc: 'Document', ppt: 'Slides', other: 'File' }
const ext = computed(() => String(props.type || (props.name && props.name.includes('.') ? props.name.split('.').pop() : '') || '').trim().toLowerCase())
const kind = computed(() => KIND[ext.value] || 'other')
const text = computed(() => (ext.value && ext.value.length <= 4 ? ext.value.toUpperCase() : 'FILE'))
const SIZE = { sm: 'size-7 rounded-md text-[8.5px]', md: 'size-[34px] rounded-lg text-[9.5px]', lg: 'size-11 rounded-[10px] text-[11.5px]' }
</script>
<template>
  <span :title="LABEL[kind]" :class="['grid shrink-0 select-none place-items-center font-bold leading-none tracking-[0.02em]', SIZE[size] || SIZE.md, toneOf(TONE[kind]).soft]">{{ text }}</span>
</template>
