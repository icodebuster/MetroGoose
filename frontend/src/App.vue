<script setup>
import Toaster from './components/app/Toaster.vue'
import DialogHost from './components/app/DialogHost.vue'
import FileViewerHost from './components/app/FileViewerHost.vue'
import { useThemeMode } from './lib/theme'

// The light / dark / system choice applies to every screen, sign-in included.
useThemeMode()
</script>
<template>
  <RouterView />
  <Toaster />
  <DialogHost />
  <FileViewerHost />
</template>
