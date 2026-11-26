import { watch } from 'vue'
import { ui } from './state'

/**
 * Display settings: text size (UI zoom) and font family. Applied to <html> so everything,
 * including pop-overs, scales together. Fonts load from Google Fonts on first use.
 */
/** 80% to 160% in 5% steps. */
export const ZOOM_STEPS = Array.from({ length: 17 }, (_, i) => Math.round((0.8 + i * 0.05) * 100) / 100)

export const FONTS = [
  { label: 'Inter', sub: 'Default', family: '"Inter"', css: 'Inter:wght@400;500;600;700' },
  { label: 'Atkinson Hyperlegible', sub: 'Designed for low vision', family: '"Atkinson Hyperlegible"', css: 'Atkinson+Hyperlegible:wght@400;700' },
  { label: 'Lexend', sub: 'Easier reading, wider letters', family: '"Lexend"', css: 'Lexend:wght@400;500;600;700' },
  { label: 'Open Sans', family: '"Open Sans"', css: 'Open+Sans:wght@400;500;600;700' },
  { label: 'Roboto', family: '"Roboto"', css: 'Roboto:wght@400;500;700' },
  { label: 'Source Sans 3', family: '"Source Sans 3"', css: 'Source+Sans+3:wght@400;500;600;700' },
  { label: 'IBM Plex Sans', family: '"IBM Plex Sans"', css: 'IBM+Plex+Sans:wght@400;500;600;700' },
  { label: 'Nunito Sans', family: '"Nunito Sans"', css: 'Nunito+Sans:wght@400;500;600;700' },
  { label: 'Public Sans', family: '"Public Sans"', css: 'Public+Sans:wght@400;500;600;700' },
  { label: 'Lato', family: '"Lato"', css: 'Lato:wght@400;700' },
  { label: 'System font', sub: 'San Francisco / Segoe UI', family: 'system-ui, -apple-system, "Segoe UI"', css: null },
]
const FALLBACK = ', ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
const loaded = new Set(['Inter'])

function loadFont(f) {
  if (!f.css || loaded.has(f.label)) return
  loaded.add(f.label)
  const link = document.createElement('link')
  link.rel = 'stylesheet'
  link.href = `https://fonts.googleapis.com/css2?family=${f.css}&display=swap`
  document.head.appendChild(link)
}

export function applyDisplay() {
  const root = document.documentElement
  watch(() => ui.zoom, (z) => { root.style.zoom = z === 1 ? '' : String(z); root.style.setProperty('--z', String(z)) }, { immediate: true })
  watch(() => ui.font, (name) => {
    const f = FONTS.find((x) => x.label === name) || FONTS[0]
    loadFont(f)
    if (f === FONTS[0]) root.style.removeProperty('--font-sans')
    else root.style.setProperty('--font-sans', f.family + FALLBACK)
  }, { immediate: true })
}

/** Current zoom of <html> (1 when not zoomed). Pop-overs and drag handles divide pointer/rect coordinates by it. */
export const currentZoom = () => ui.zoom || 1
