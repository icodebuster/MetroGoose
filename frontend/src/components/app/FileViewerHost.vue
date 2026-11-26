<script setup>
/**
 * The app's one document viewer: the kit's Lightbox, mounted once in App.vue.
 * Open it from anywhere with viewFiles() from lib/ui; an imported PDF is described with pdfFile().
 */
import { viewer } from '@/lib/ui'
</script>
<template>
  <Lightbox v-model:open="viewer.open" v-model:index="viewer.index" :items="viewer.items" label="Document viewer" />
</template>
