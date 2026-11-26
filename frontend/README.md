# MetroGoose web app

Vue 3, vue-router, Tailwind CSS 4 and Vite, in plain JavaScript. The UI kit in `src/components/ui` is copied from a separate project; pages are built from it.

## Run

```bash
npm install
npm run dev        # http://localhost:5173, with /api proxied to http://localhost:8000
npm run build      # dist/
npm run preview    # serves dist/ on http://localhost:4173
```

Set `VITE_API_TARGET` to proxy `/api` somewhere else. Needs Node 20 or newer.

For production, `Dockerfile` builds the app and serves it with nginx. nginx sends `/api` to `API_UPSTREAM` (default `http://backend:8000`) and serves `index.html` for every other path.

## Structure

```
src/
  main.js               bootstrap: theme, kit registered globally, what happens on a 401
  App.vue               RouterView + toasts + confirm/prompt dialogs
  router.js             routes (lazy) and the sign-in guard
  styles.css            Tailwind import and the design tokens (colours, type, shadows, dark mode)
  components/
    ui/                 the UI kit (Btn, Card, DataTable, PageHeader, charts ...). SankeyChart.vue is the one addition.
    app/                shell and shared page pieces: AppShell, AppSidebar, AppTopbar, Toaster, DialogHost, FileViewerHost, DataFrame, PeriodBar, TransactionDrawer
  lib/
    api.js              the API client
    money.js            dollar and date formatting for the money pages
    nav.js              sidebar groups and items
    state.js            sidebar size, folded groups, zoom (saved in the browser)
    theme.js            light / dark / system and the brand colour
    charts.js, tones.js, format.js, dates.js, ui.js, actions.js ...   kit helpers
    spending/           analytics and formatting for the Coles spending pages
  composables/          useLoad (API calls), useTable (lists), useForm (forms), useFillHeight
  stores/
    auth.js             the signed-in user
    meta.js             categories, accounts, merchants, coverage and AI status. categoryByKey() and categoryName() find a built-in category whatever it is called
    period.js           the date range and account every money page is filtered by
    review.js           review queue count for the sidebar badge
    spending.js         the Coles receipt dataset, its joins and the shared filters
    views.js            saved table views (per browser)
  pages/
    LoginPage.vue, NotFoundPage.vue
    money/ planning/ spending/ data/ settings/     one <Name>Page.vue per route; _parts/ holds pieces shared inside an area
```

## Adding a page

1. Create `src/pages/<area>/<Name>Page.vue`. Kit components need no import. Start with `<PageHeader title sub :crumbs>`.
2. Add a child route in `src/router.js` with `page(path, name, () => import(...), title, navKey)`. `title` becomes the document title (`<title> - MetroGoose`) and the top bar title; `navKey` is the sidebar item to light up.
3. If it needs a sidebar entry, add an item to `NAV` in `src/lib/nav.js` (`key`, `label`, `icon`, `to`). Icon names are in `src/lib/icons.js`.

Rules the kit follows, and pages should too:

- Tailwind utilities with the tokens only (`bg-surface`, `text-ink`, `text-ink-3`, `border-line`, `brand-*`). No hex colours, no `bg-white`; fixed status colours carry a `dark:` pair (`text-emerald-700 dark:text-emerald-300`).
- Complete class names only. Never build one from a variable; use `tone(t)` from `lib/tones.js` or an object of full strings.
- Sentence case. A hyphen, never an em dash. No `v-html`. Never a native `<select>`: use `SelectInput` or `SelectMenu`.
- Page text is generic: no names of people, places or employers. Check a built-in category by its `key` (`c.key === 'uncategorised'`), and show its name with `categoryName('savings_in', 'Savings brought in')`.
- Lists use `useTable()` with `DataTable`, `Toolbar`, `ViewChips`, `FilterChip`, `TableControls` and `Pager`. Rows need an `id`.
- Stat rows use a responsive grid of `StatTile` (`grid grid-cols-2 gap-4 lg:grid-cols-4`). `StatGrid` has a fixed column count, so keep it for narrow panels.
- Every page must fit a 390px screen without scrolling the page sideways. Wide tables scroll inside `DataTable`.

## API client

```js
import { api, ApiError } from '@/lib/api'

const rows = await api.get('/transactions', { from: '2026-08-01', account_id: 1 })  // GET /api/transactions?from=...
await api.patch(`/transactions/${id}`, { category_id: 4 })
await api.upload('/imports', formData)                                               // multipart
```

- Paths are relative to `/api`. `null`, `undefined` and `''` params are left out; arrays repeat the key.
- Methods: `get(path, params)`, `post(path, body)`, `put`, `patch`, `del(path, params)`, `upload(path, FormData)`.
- The session is an httpOnly cookie, so every call sends credentials.
- A failure throws `ApiError` with `status` (0 when the server cannot be reached), `message` (FastAPI's `detail`, or its validation errors joined) and `body`. Show it with `toast(e.message, 'error')`.
- A 401 from anything outside `/auth/` clears the session and opens `/login?next=<where you were>`.

## Stores

Plain reactive modules, no Pinia.

- `stores/auth.js`: `auth.user` (`{ id, email, display_name, member_id }` or null), `auth.ready`, `load()` (GET `/auth/me`), `login(email, password)` (POST `/auth/login`), `logout()` (POST `/auth/logout`).
- `stores/review.js`: `const { count, refresh } = useReviewCount()` (GET `/review/count` -> `{ count }`). The shell refreshes it on every navigation; call `refresh()` after an import or a confirm.
- `stores/spending.js`: `const { db, scope, status, error, load, reload, filters } = useSpending()`. One GET `/spending/dataset`, cached. `scope` is `{ invoices, items }` after the shared filters. Call `reload()` after an import or a product change.
- `stores/views.js`: saved views for `useTable()`, keyed by the table's `key`.

Feedback comes from `lib/ui.js`: `toast(message, 'success' | 'error' | 'info')`, `await confirm({ title, body, confirmLabel, danger })`, `await prompt({ title, label })`.

The original PDF of an imported document opens in the app's one viewer (the kit's `Lightbox`, mounted in `App.vue` by `components/app/FileViewerHost.vue`): `viewFiles([pdfFile(documentId, fileName, 'a line about it')])`. Pass several files and an index to let the viewer step between them.

## Shared pieces for pages that load from the API

- `composables/useLoad.js`: `const load = useLoad(() => api.get('/expenses', params.value), { watch: params })` gives `data`, `status`, `error`, `refreshing`, `reload`.
- `components/app/DataFrame.vue`: page header, the shared period and account bar, and the loading and error states. Pass it the `load` object.
- `stores/period.js`: the one date range and account every money page is filtered by. `stores/meta.js`: categories, accounts, merchants, coverage and AI status.
- `components/app/TransactionDrawer.vue`: one bank transaction; recategorise, save a rule, break a payment down into items. Open it by routing to `?id=<transaction id>`.
- `lib/money.js`: `dollars`, `signed`, `day`, `monthLabel` and the labels for nature and flow.
- `pages/money/_parts/EntryTable.vue`: a searchable table of ledger entries, used by the income, category and merchant pages.
