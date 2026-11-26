<script setup>
/**
 * The frame around every signed-in page: sidebar, top bar and the page itself.
 * From 768px the sidebar is fixed on the left (it collapses and resizes); below that it is a drawer opened from the top bar.
 */
import { computed, onBeforeUnmount, onMounted, provide, reactive, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ui, SIDEBAR } from '@/lib/state'
import { useReviewCount } from '@/stores/review'
import AppSidebar from './AppSidebar.vue'
import AppTopbar from './AppTopbar.vue'

const route = useRoute()
// Required-field counter for the current page: <Field req> adds to it and <PageHeader> prints the "* required" note.
provide('formMeta', reactive({ required: 0 }))

const sbWidth = computed(() => (ui.collapsed ? SIDEBAR.collapsed : ui.sidebarW) + 'px')
const { refresh } = useReviewCount()

// Moving to another page closes the drawer and refreshes the review badge.
watch(() => route.fullPath, () => { ui.mobileNav = false; refresh() }, { immediate: true })

function onKey(e) { if (e.key === 'Escape' && ui.mobileNav) ui.mobileNav = false }
// The page behind an open drawer does not scroll.
watch(() => ui.mobileNav, (open) => { document.body.style.overflow = open ? 'hidden' : '' })
onMounted(() => document.addEventListener('keydown', onKey))
onBeforeUnmount(() => { document.removeEventListener('keydown', onKey); document.body.style.overflow = ''; ui.mobileNav = false })
</script>
<template>
  <div class="min-h-[var(--vh)]" :style="{ '--sb-w': sbWidth }">
    <a href="#page" class="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[95] focus:rounded-lg focus:bg-surface focus:px-3 focus:py-2 focus:text-ink focus:shadow-lg">Skip to content</a>
    <AppSidebar :active="route.meta.nav" />

    <!-- small screens: the same navigation as a drawer -->
    <Transition enter-from-class="opacity-0" enter-active-class="transition-opacity duration-200" leave-to-class="opacity-0" leave-active-class="transition-opacity duration-150">
      <div v-if="ui.mobileNav" class="fixed inset-0 z-[60] bg-black/50 md:hidden" @click="ui.mobileNav = false" />
    </Transition>
    <Transition enter-from-class="-translate-x-full" enter-active-class="transition-transform duration-200 ease-out motion-reduce:transition-none" leave-to-class="-translate-x-full" leave-active-class="transition-transform duration-150 ease-in motion-reduce:transition-none">
      <div v-if="ui.mobileNav" class="fixed inset-y-0 left-0 z-[61] md:hidden" role="dialog" aria-modal="true" aria-label="Menu">
        <AppSidebar mobile :active="route.meta.nav" @close="ui.mobileNav = false" />
      </div>
    </Transition>

    <div :class="['flex min-w-0 flex-col pl-[var(--sb-w)] max-md:pl-0', !ui.resizing && 'transition-[padding] duration-300 ease-[cubic-bezier(.2,.8,.2,1)] motion-reduce:transition-none']">
      <AppTopbar />
      <main id="page" tabindex="-1" class="w-full min-w-0 px-8 pb-16 pt-7 outline-none max-md:px-4 max-md:pt-5">
        <RouterView />
      </main>
    </div>
  </div>
</template>
