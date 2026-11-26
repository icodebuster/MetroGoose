import { onBeforeUnmount, onMounted, reactive, watch } from 'vue'

/**
 * Colour theme and light/dark mode.
 * - Brand colour: a preset or any hex. The brand scale (50-900) is mixed from that one colour and injected as
 *   CSS variables, so everything drawn with brand-* tokens follows it. Applies to the whole app.
 * - Mode: light | dark | system. App.vue calls useThemeMode() once, so the mode applies to every screen.
 * Both are saved per browser. themeCSS() returns the tokens to paste into src/styles.css to make a theme the default.
 */
export const DEFAULT_BRAND = '#10A37F'
export const BRAND_PRESETS = [
  { label: 'Teal', hex: DEFAULT_BRAND },
  { label: 'Blue', hex: '#2563EB' },
  { label: 'Indigo', hex: '#4F46E5' },
  { label: 'Violet', hex: '#7C3AED' },
  { label: 'Rose', hex: '#E11D48' },
  { label: 'Orange', hex: '#EA580C' },
  { label: 'Amber', hex: '#D97706' },
  { label: 'Cyan', hex: '#0891B2' },
  { label: 'Slate', hex: '#475569' },
]
export const MODES = [{ key: 'light', label: 'Light', icon: 'sun' }, { key: 'dark', label: 'Dark', icon: 'moon' }, { key: 'system', label: 'System', icon: 'monitor' }]

const KEY = 'metrogoose.theme'
function load() { try { return JSON.parse(localStorage.getItem(KEY) || '{}') } catch { return {} } }
const saved = load()
const isHex = (s) => /^#[0-9a-f]{6}$/i.test(s || '')
export const theme = reactive({ brand: isHex(saved.brand) ? saved.brand.toUpperCase() : DEFAULT_BRAND, mode: MODES.some((m) => m.key === saved.mode) ? saved.mode : 'light' })

/* ---- colour maths: mix in OKLab (perceptually even), output sRGB hex ---- */
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
const gam = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)
function hexToLab(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(hex.slice(i, i + 2), 16) / 255))
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s]
}
function labToHex([L, A, B]) {
  const l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3, m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3, s = (L - 0.0894841775 * A - 1.291485548 * B) ** 3
  const rgb = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]
  return '#' + rgb.map((c) => Math.round(Math.min(1, Math.max(0, gam(c))) * 255).toString(16).padStart(2, '0')).join('').toUpperCase()
}
/** `pct`% of `hex` mixed into `other` (both hex). */
export function mixHex(hex, pct, other) {
  const a = hexToLab(hex), b = hexToLab(other), t = pct / 100
  return labToHex(a.map((v, i) => v * t + b[i] * (1 - t)))
}
function luminance(hex) { const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(hex.slice(i, i + 2), 16) / 255)); return 0.2126 * r + 0.7152 * g + 0.0722 * b }
/** White text on the brand colour unless that would fall under 3:1 contrast (yellows, light greens), then near-black. */
export const onBrand = (hex) => (1.05 / (luminance(hex) + 0.05) >= 3 ? '#FFFFFF' : '#101828')

/** Light brand scale for any colour: tints towards white below 500, shades towards black above. */
export function brandScale(hex) {
  const W = '#FFFFFF', K = '#000000'
  return {
    50: mixHex(hex, 8, W), 100: mixHex(hex, 18, W), 200: mixHex(hex, 36, W), 300: mixHex(hex, 64, W), 400: mixHex(hex, 84, W),
    500: hex.toUpperCase(), 600: mixHex(hex, 88, K), 700: mixHex(hex, 77, K), 800: mixHex(hex, 63, K), 900: mixHex(hex, 50, K),
  }
}
const vars = (hex) => [...Object.entries(brandScale(hex)).map(([k, v]) => `--color-brand-${k}: ${v};`), `--color-on-brand: ${onBrand(hex)};`]

/** Tokens to paste into the @theme block of src/styles.css (replaces the brand lines). Dark mode derives from brand-500 by itself. */
export function themeCSS(hex = theme.brand) {
  const name = BRAND_PRESETS.find((p) => p.hex === hex)?.label || 'Custom'
  return [`/* Brand: ${name} ${hex}. Paste into @theme in src/styles.css, replacing the --color-brand-* and --color-on-brand lines. */`, ...vars(hex).map((v) => '  ' + v)].join('\n')
}

/* ---- applying it ---- */
let darkUsers = 0
const mq = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null
export const isDark = () => theme.mode === 'dark' || (theme.mode === 'system' && !!mq?.matches)
function applyMode() { document.documentElement.classList.toggle('dark', darkUsers > 0 && isDark()) }
function applyBrand(hex) {
  let el = document.getElementById('metrogoose-brand')
  if (hex === DEFAULT_BRAND) { el?.remove(); return } // the hand-tuned default scale in styles.css
  if (!el) { el = document.createElement('style'); el.id = 'metrogoose-brand'; document.head.appendChild(el) }
  // html:root outranks the @theme defaults; html.dark keeps its own brand tints, mixed from this brand-500.
  el.textContent = `html:root { ${vars(hex).join(' ')} }`
}

/** Called once from main.js. */
export function applyTheme() {
  watch(() => theme.brand, applyBrand, { immediate: true })
  watch(() => theme.mode, applyMode)
  mq?.addEventListener?.('change', applyMode)
  watch(() => [theme.brand, theme.mode], () => { try { localStorage.setItem(KEY, JSON.stringify({ brand: theme.brand, mode: theme.mode })) } catch { /* storage unavailable */ } })
}

/** Use in a screen that supports dark mode: <html> gets .dark (per theme.mode) while it is mounted. */
export function useThemeMode() {
  onMounted(() => { darkUsers++; applyMode() })
  onBeforeUnmount(() => { darkUsers--; applyMode() })
}
