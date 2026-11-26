import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { ui } from '@/lib/state'
import { currentZoom } from '@/lib/display'

/**
 * Height (px) that lets an element fill the viewport from where it starts, minus a bottom gap.
 * For two-pane screens (inbox, chat) that should use the whole window instead of a fixed box.
 * const h = useFillHeight(el, { gap: 24, min: 480 });  <div ref="el" :style="{ height: h + 'px' }">
 */
export function useFillHeight(el, { gap = 24, min = 480 } = {}) {
  const height = ref(min)
  function measure() {
    const n = el.value?.$el || el.value
    if (!n?.getBoundingClientRect) return
    const z = currentZoom()
    const top = (n.getBoundingClientRect().top + window.scrollY) / z
    height.value = Math.max(min, Math.round(window.innerHeight / z - top - gap))
  }
  let stop
  onMounted(() => { measure(); nextTick(measure); window.addEventListener('resize', measure); stop = watch(() => ui.zoom, () => nextTick(measure)) })
  onBeforeUnmount(() => { window.removeEventListener('resize', measure); stop?.() })
  return height
}
