import { onBeforeUnmount, ref } from 'vue'
import { toast } from '@/lib/ui'

/** Write to the clipboard. Falls back to a hidden textarea where the async API is missing or refused. Never throws. */
export async function writeClipboard(text) {
  try {
    if (navigator.clipboard?.writeText) { await navigator.clipboard.writeText(text); return true }
  } catch { /* blocked: try the fallback */ }
  try {
    const ta = document.createElement('textarea')
    ta.value = text
    ta.setAttribute('readonly', '')
    ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0'
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    ta.remove()
    return ok
  } catch { return false }
}

/**
 * Copy with a short "copied" state, shared by <CopyButton> and <CopyField>.
 *   const { copied, copy } = useCopy()        await copy('Q20057.01_01', 'Quote number copied')
 * copied stays true for `ms` (1.5s). A blocked clipboard shows an error toast and resolves false.
 */
export function useCopy(ms = 1500) {
  const copied = ref(false)
  let timer = null
  async function copy(text, message) {
    const ok = await writeClipboard(String(text ?? ''))
    if (!ok) { toast('Clipboard is not available here', 'error'); return false }
    copied.value = true
    clearTimeout(timer)
    timer = setTimeout(() => { copied.value = false }, ms)
    if (message) toast(message)
    return true
  }
  onBeforeUnmount(() => clearTimeout(timer))
  return { copied, copy }
}
