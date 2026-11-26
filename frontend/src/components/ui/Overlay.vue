<script setup>
/**
 * Shows a page dimmed underneath and a modal/drawer/popover on top. Used for pages that are
 * really fragments (modals, drawers) in the product.
 * <Overlay side="right"><template #base><CompanyDetailBase /></template><Drawer ...>...</Drawer></Overlay>
 * Opened from a button: <Overlay v-if="open" @close="open = false"><Modal title="..." @close="open = false">...</Modal></Overlay>
 * side: center (default) | right | none (no positioning: place your own popover)
 * Emits `close` when the dimmed backdrop is clicked.
 * A right-hand drawer slides in when it opens and slides out when it closes, however it is closed.
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'
const props = defineProps({ side: { type: String, default: 'center' } })
defineEmits(['close'])

/* A right-hand drawer slides in when it opens and slides away when it closes. The reduced-motion setting turns both off. */
const root = ref(null)
const still = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
const slides = () => props.side === 'right' && !!root.value?.firstElementChild && typeof root.value.animate === 'function' && !still()
onMounted(() => {
  if (!slides()) return
  root.value.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 160, easing: 'ease-out' })
  root.value.firstElementChild.animate([{ transform: 'translateX(100%)' }, { transform: 'translateX(0)' }], { duration: 220, easing: 'cubic-bezier(.2, .8, .2, 1)' })
})
// Whoever opened the drawer removes it the moment it closes (a v-if, or a route change), so there is nothing left on the page to
// animate. A lifeless copy takes its place for a fifth of a second and slides away; it cannot be clicked, focused or read aloud.
onBeforeUnmount(() => {
  if (!slides()) return
  const el = root.value, ghost = el.cloneNode(true)
  const from = el.querySelectorAll('*'), to = ghost.querySelectorAll('*')
  from.forEach((n, i) => { // a copy does not carry what was typed or how far a list was scrolled
    const g = to[i]
    if (!g) return
    if ('value' in n && n.tagName !== 'BUTTON') { try { g.value = n.value } catch { /* file inputs refuse a value */ } }
    g.removeAttribute('id')
  })
  ghost.inert = true
  ghost.setAttribute('aria-hidden', 'true')
  ghost.style.pointerEvents = 'none'
  document.body.appendChild(ghost)
  from.forEach((n, i) => { if (n.scrollTop && to[i]) to[i].scrollTop = n.scrollTop })
  const gone = () => ghost.remove()
  ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: 'ease-in', fill: 'forwards' })
  ghost.firstElementChild.animate([{ transform: 'translateX(0)' }, { transform: 'translateX(100%)' }], { duration: 200, easing: 'ease-in', fill: 'forwards' }).finished.then(gone, gone)
  setTimeout(gone, 450) // in case the animation never reports back
})
</script>
<template>
  <div v-if="$slots.base" class="pointer-events-none saturate-[.9]"><slot name="base" /></div>
  <div ref="root" data-overlay @click.self="$emit('close')" :class="['fixed inset-0 z-40 flex overflow-y-auto bg-[rgba(16,24,40,.48)] dark:bg-black/65', side === 'right' ? 'items-stretch justify-end' : side === 'none' ? '' : 'items-start justify-center px-6 pb-6 pt-[72px] max-sm:px-3 max-sm:pt-10']">
    <slot />
  </div>
</template>
