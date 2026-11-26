/**
 * Everything a list page needs: search, filters, view chips, sorting, column visibility,
 * saved views (kept in this browser, see stores/views.js) and CSV export.
 *
 *   const t = useTable({
 *     key: '/companies',                                  // saved views are stored under this key
 *     rows: () => rows.value,                             // source rows (function or ref)
 *     columns: [{ key: 'name', label: 'Company', sort: (r) => r.name }, { key: 'pipe', label: 'Pipeline', align: 'right', sort: (r) => r.pipe }],
 *     search: (r) => `${r.name} ${r.abn}`,                // text searched by the search box
 *     views: [{ key: 'all', label: 'All companies', match: () => true }, { key: 'active', label: 'Active', match: (r) => r.status === 'Active' }],
 *     filters: { role: { label: 'Role', options: ['Client', 'Supplier'], match: (r, v) => r.roles.includes(v) } },   // chips let the user tick several values (value = array); `single: true` keeps a filter one-value
 *     sort: { key: 'name', dir: 'asc' },
 *     pageSize: 25,
 *   })
 *   <DataTable :columns="t.columns.value" :rows="t.pageRows.value" @sort="t.setSort" check :selected-ids="[...t.selected.value]" @select="t.select">
 *   <Toolbar search="Search..." v-model:q="t.q.value">  <Pager :table="t" />
 *   <TableControls :table="t" export-name="companies" />      // Columns / Save view / Export buttons
 *   <ViewChips :table="t" />                                   // the view chips row
 *   <FilterChip :table="t" name="role" />                      // one filter dropdown chip
 */
import { computed, reactive, ref, unref } from 'vue'
import { savedViews as store } from '@/stores/views'
import { prompt, toast } from '@/lib/ui'
import { downloadCSV } from '@/lib/actions'

export function useTable(cfg) {
  const q = ref('')
  const filters = reactive(Object.fromEntries(Object.keys(cfg.filters || {}).map((k) => [k, null])))
  const sort = reactive({ key: cfg.sort?.key || null, dir: cfg.sort?.dir || 'asc' })
  const hidden = reactive(new Set(cfg.hidden || []))
  const view = ref(cfg.views?.[0]?.key || 'all')
  const page = ref(1)
  const pageSize = cfg.pageSize || 25
  const selected = ref(new Set())
  const select = (ids) => (selected.value = new Set(ids))
  const clearSelection = () => (selected.value = new Set())

  const source = () => (typeof cfg.rows === 'function' ? cfg.rows() : unref(cfg.rows)) || []
  const savedViews = computed(() => store[cfg.key] || [])
  const views = computed(() => [...(cfg.views || []), ...savedViews.value.map((v) => ({ key: 'saved:' + v.id, label: v.name, saved: true, match: (cfg.views || []).find((b) => b.key === v.state?.base)?.match || (() => true), state: v.state }))])
  const activeView = computed(() => views.value.find((v) => v.key === view.value) || views.value[0])

  const filteredBy = (viewKey) => {
    const v = views.value.find((x) => x.key === viewKey)
    let rows = source()
    if (v?.match) rows = rows.filter(v.match)
    const t = q.value.trim().toLowerCase()
    if (t && cfg.search) rows = rows.filter((r) => cfg.search(r).toLowerCase().includes(t))
    for (const [k, val] of Object.entries(filters)) {
      if (val == null || val === '' || !cfg.filters[k]?.match) continue
      if (cfg.filters[k].range) { rows = rows.filter((r) => cfg.filters[k].match(r, val)); continue }
      const vals = Array.isArray(val) ? val : [val] // chips can pick several values: a row matches any of them
      if (!vals.length) continue
      rows = rows.filter((r) => vals.some((v) => cfg.filters[k].match(r, v)))
    }
    return rows
  }
  const filtered = computed(() => filteredBy(view.value))
  const sorted = computed(() => {
    const col = cfg.columns.find((c) => c.key === sort.key)
    if (!col || !col.sort) return filtered.value
    const get = typeof col.sort === 'function' ? col.sort : (r) => r[col.key]
    const dir = sort.dir === 'desc' ? -1 : 1
    return [...filtered.value].sort((a, b) => { const x = get(a), y = get(b); if (x == null) return 1; if (y == null) return -1; return (x > y ? 1 : x < y ? -1 : 0) * dir })
  })
  const total = computed(() => sorted.value.length)
  const pages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
  const pageRows = computed(() => { if (page.value > pages.value) page.value = pages.value; return sorted.value.slice((page.value - 1) * pageSize, page.value * pageSize) })
  const columns = computed(() => cfg.columns.filter((c) => !hidden.has(c.key)).map((c) => ({ ...c, sort: c.sort ? (sort.key === c.key ? sort.dir : true) : undefined })))

  function setSort(key) {
    const col = cfg.columns.find((c) => c.key === key)
    if (!col?.sort) return
    if (sort.key === key) sort.dir = sort.dir === 'asc' ? 'desc' : 'asc'
    else { sort.key = key; sort.dir = 'asc' }
  }
  function setView(key) {
    view.value = key
    page.value = 1
    const v = views.value.find((x) => x.key === key)
    if (v?.state) { q.value = v.state.q || ''; Object.assign(filters, v.state.filters || {}) }
  }
  const toggleColumn = (key) => (hidden.has(key) ? hidden.delete(key) : hidden.add(key))
  /** Is value `v` part of filter `name`? (filters hold one value or an array of values) */
  const has = (name, v) => { const x = filters[name]; return Array.isArray(x) ? x.includes(v) : x != null && x !== '' && x === v }
  /** Add or remove `v` in filter `name` (multi-value); `only: true` replaces the selection. */
  function toggleValue(name, v, only = false) {
    if (v == null) { filters[name] = null; page.value = 1; return }
    const cur = Array.isArray(filters[name]) ? filters[name] : filters[name] != null && filters[name] !== '' ? [filters[name]] : []
    const next = only ? (cur.length === 1 && cur[0] === v ? [] : [v]) : cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v]
    filters[name] = next.length ? next : null
    page.value = 1
  }
  const countFor = (viewKey) => filteredBy(viewKey).length
  const clearFilters = () => { q.value = ''; for (const k of Object.keys(filters)) filters[k] = null; page.value = 1 }
  const activeFilterCount = computed(() => Object.values(filters).filter((v) => v != null && v !== '' && !(Array.isArray(v) && !v.length)).length + (q.value ? 1 : 0))

  async function saveView() {
    const name = await prompt({ title: 'Save this view', body: 'The current search and filters are saved as a chip on this page.', label: 'View name', placeholder: 'e.g. Large payments' })
    if (!name) return
    const list = (store[cfg.key] = store[cfg.key] || [])
    const rec = { id: list.reduce((m, v) => Math.max(m, v.id), 0) + 1, name, state: { q: q.value, filters: { ...filters }, base: String(view.value).startsWith('saved:') ? activeView.value?.state?.base : view.value } }
    list.push(rec)
    view.value = 'saved:' + rec.id
    toast(`View "${name}" saved`)
  }
  function deleteView(key) {
    const id = Number(String(key).replace('saved:', ''))
    const list = store[cfg.key] || []
    const i = list.findIndex((v) => v.id === id)
    if (i >= 0) { const [v] = list.splice(i, 1); toast(`View "${v.name}" removed`) }
    if (view.value === key) view.value = cfg.views?.[0]?.key || 'all'
  }
  function exportCSV(name = 'export') {
    const cols = cfg.columns.filter((c) => !hidden.has(c.key))
    const rows = sorted.value.map((r) => Object.fromEntries(cols.map((c) => [c.key, c.csv ? c.csv(r) : typeof c.sort === 'function' && c.sortForCsv !== false && typeof r[c.key] === 'object' ? c.sort(r) : r[c.key]])))
    downloadCSV(name, rows, cols.map((c) => ({ key: c.key, label: c.label })))
  }

  return { q, filters, sort, setSort, hidden, has, toggleValue, selected, select, clearSelection, toggleColumn, allColumns: cfg.columns, columns, view, setView, views, activeView, savedViews, saveView, deleteView, countFor, rows: sorted, filtered, total, page, pages, pageSize, pageRows, clearFilters, activeFilterCount, exportCSV, cfg }
}
