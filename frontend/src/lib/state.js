import { reactive, watch } from 'vue'

/** App-wide UI state: sidebar size and folded groups, text zoom and font. Saved per browser. */
const SIDEBAR_DEFAULT = 248
export const SIDEBAR = { min: 200, max: 380, collapsed: 72, default: SIDEBAR_DEFAULT, snap: 140 }
const KEY = 'metrogoose.sidebar'

function load() {
  try { return JSON.parse(localStorage.getItem(KEY) || '{}') } catch { return {} }
}
const saved = load()

export const ui = reactive({
  collapsed: !!saved.collapsed,
  sidebarW: Math.min(SIDEBAR.max, Math.max(SIDEBAR.min, saved.w || SIDEBAR_DEFAULT)),
  resizing: false,
  mobileNav: false, // the sidebar drawer on small screens
  zoom: typeof saved.zoom === 'number' && saved.zoom >= 0.8 && saved.zoom <= 1.6 ? Math.round(saved.zoom * 20) / 20 : 1,
  font: saved.font || 'Inter',
  closedGroups: Array.isArray(saved.closedGroups) ? saved.closedGroups : [],
})

watch(() => [ui.collapsed, ui.sidebarW, ui.closedGroups.length, ui.zoom, ui.font], () => {
  try { localStorage.setItem(KEY, JSON.stringify({ collapsed: ui.collapsed, w: ui.sidebarW, closedGroups: ui.closedGroups, zoom: ui.zoom, font: ui.font })) } catch { /* storage unavailable */ }
})
