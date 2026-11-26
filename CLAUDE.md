# MetroGoose

Household money app. One install serves one household, and the code holds nothing about any particular one. CommBank statement PDFs and Coles receipt PDFs are parsed, checked, categorised and stored in PostgreSQL; a Vue app shows income, expenses, planning and Coles spending.

Read these before larger changes, and keep them current when behaviour changes:

- [README.md](README.md): setup, everyday use, how the numbers work.
- [docs/PRD.md](docs/PRD.md): every feature, page, rule, calculation and endpoint as built. Update it in the same change when behaviour changes.
- [docs/architecture.md](docs/architecture.md): data flow, tables, categorisation, receipt matching, the ledger.
- [frontend/README.md](frontend/README.md): frontend structure, kit rules, API client, stores.
- [docs/aws-deployment.md](docs/aws-deployment.md): phase 2 hosting. Not built yet.

## Commands

Everything runs through the [Makefile](Makefile), from the project root. `make` on its own lists every command. Each one starts the database and installs dependencies first if needed.

```bash
make dev                              # database, API on :8000, web app on http://localhost:5173
make api                              # only the API       make web    only the web app
make test                             # 33 backend tests, about two seconds
make test ARGS="tests/test_2_ledger.py -k name"
make build                            # the frontend check: must finish with no errors
make check                            # test + build
make migrate                          # apply migrations
make migration m="what changed"       # autogenerate a migration after editing models.py
make seed                             # starting data, data/household.json if present, first users; safe to re-run
make import-check                     # dry run of importing data/, no AI, saves nothing
make dev API_PORT=8001 WEB_PORT=5174  # when the usual ports are taken
```

There is no linter and no frontend test suite. A change is verified by `make check`, and for UI work by opening the page.

In `backend/`, run tools as `.venv/bin/python -m <tool>` (`-m uvicorn`, `-m alembic`, `-m pytest`), as the Makefile does.

A new routine command goes in the Makefile as a target with a `## description`, so it shows up in `make`.

## Layout

```
backend/app/
  models.py        every table (SQLAlchemy 2)
  parsers/         commbank.py, coles.py, pdf_text.py: PDF text to structured rows
  services/        importer, tagging (rules), matching (receipt to bank row), ai, ledger, storage
  api/             one router per area: auth, money, planning, spending, data, settings
  seed/            reference.py and catalog.json: built-in categories, starter rules, Coles catalogue
  cli.py           migrate, seed, import, import-folder, set-password, categorise
  config.py        all settings, from the root .env
backend/alembic/   migrations
backend/tests/     pytest
frontend/src/
  components/ui/   the UI kit (copied in)
  components/app/  shell and shared page pieces
  pages/           money, planning, spending, data, settings
  lib/ stores/ composables/
data/              the real PDFs and household.json. Never in git
household.example.json   sample of a household file
```

## Backend rules

- **Every figure comes from `services/ledger.py`.** It builds one list of entries (bank rows, hand-entered items, provisional receipts) and derives totals, categories, run-rate, bills and projections from it. Change how a number is worked out there, not in a router or a page.
- **Imports are all or nothing.** A statement whose running balance does not reconcile, or a receipt that does not add up to its printed total, is rejected whole with a reason. Do not loosen a check to get a file through; fix the parser.
- **Money is `Decimal` and `numeric(12,2)`**, never float. Expenses are negative on `bank_transaction`, as the bank prints them.
- **Schema changes need a migration.** Edit `models.py`, run `make migration m="..."`, and read the generated file before `make migrate`.
- **Built-in categories are found by `category.key`, never by name.** A household may rename any of them, so `c.key == "groceries"`, not `c.name == "Groceries"`. The frontend uses `categoryByKey()` and `categoryName()` from `stores/meta.js`.
- **Nothing about one household goes in the code.** People, accounts, employers, local shops, amounts and dates belong in a household file (`data/household.json`, format in `household.example.json`) or are entered in the app. `seed/reference.py` holds only what every household gets.
- **Every router except `/api/auth` and `/api/health` requires a login** through `dependencies=[Depends(current_user)]`. A new router does the same.
- **Settings go through `config.py`** and `.env.example`. Nothing that differs between a laptop and AWS is hard-coded.
- **AI only fills gaps.** Rules and the catalogue run first; `services/ai.py` is asked only about unmatched descriptions and new products. It is sent description text and money direction, or a product name and size. Never amounts, balances, account numbers or whole statements. Every suggestion is applied and flagged for review. The app must work with no key set.
- Line length is long (about 160) and there is no formatter; match the surrounding style. Docstrings and comments are plain sentences that say why.

### Tests

- Tests use the `metrogoose_test` database, created automatically next to the real one, with a made-up household (`tests/household.json`, Alex and Sam) and made-up documents (`tests/samples.py`). They never call the AI.
- The files are numbered because they share one database and run in order: `test_0_seed` checks an empty install, `test_2_ledger` checks the state straight after import, `test_3_api` then changes it. A new test that changes data goes in or after `test_3_api`, or it breaks the ledger assertions.
- Never put real statement or receipt content in tests, fixtures or seed data.

## Frontend rules

- **All UI comes from the UI kit** in `frontend/src/components/ui`, which is copied in from a separate project. If a screen needs a component the kit does not have, say so and ask; do not quietly invent one. Three things differ from the source kit: `SankeyChart` exists only here, `FileDrop` hands back the real file, and the names in its examples and storage keys were made neutral.
- Kit components are registered globally in `main.js`, so pages use `<Btn>`, `<Card>`, `<DataTable>` with no import.
- Plain JavaScript, no TypeScript. Stores are plain reactive modules, no Pinia.
- API calls go through `lib/api.js` and `composables/useLoad.js`; pages that load data wrap in `components/app/DataFrame.vue`. The session is an httpOnly cookie.
- Tailwind with the design tokens only (`bg-surface`, `text-ink`, `border-line`, `brand-*`): no hex colours, no `bg-white`, and complete class names, never built from a variable.
- Sentence case. A hyphen, never an em dash. No `v-html`. No native `<select>`.
- Page text is generic: no names of people, places, employers or local shops, and no fixed number of accounts. Where a page names a built-in category, it shows the household's own name for it.
- Every page must fit a 390px screen without scrolling sideways.
- Adding a page: a file in `src/pages/<area>/`, a route in `src/router.js`, and an item in `src/lib/nav.js` if it needs a sidebar entry. Details are in [frontend/README.md](frontend/README.md).

## Domain rules that are easy to get wrong

These are carried by category kinds, natures and settings. Do not hard-code them elsewhere.

- Savings brought in (kind `savings_in`) are money in but never income. Savings sent out are `savings_out`.
- Transfers between the household's own accounts (kind `transfer`) are left out of every total.
- One-time costs (nature `one_time`) are kept out of averages and projections, but count in total expenses.
- Averages start on the `average_from` setting, or the first day loaded until it is set. Each account is averaged over the weeks its own statements cover.
- A receipt newer than the bank data counts as provisional spending in the `groceries` category, then links to its bank row when the statement arrives. It must never be counted twice.
- Money in that no rule matches is a refund (`refunds`). Money out that no rule matches is `uncategorised` and waits in Review.

## The user's own install

The user runs this app for their own household. Its starting data is in `data/household.json` (private, not in git), and their database keeps their own names for some built-in categories, so what they see on a page can differ from the generic names in the code. Never copy anything from that file or the database into code, tests, docs or examples.

## Privacy

This is real bank data.

- Never commit `.env`, anything under `data/` (which includes `household.json` and backups) or `data-raw/`, a PDF, or a database dump. `.gitignore` covers these; check `git status` before a commit.
- Do not paste real transactions, balances or account numbers into code, tests, docs, commit messages or anything sent to an outside service.
- Ports are bound to `127.0.0.1` in `docker-compose.yml`. Keep it that way.

## Working with the user

- On a large task, settle the requirements with questions first, then build without check-ins.
- Text the user reads (UI copy, README, docs) is plain and short: sentence case, no em dashes, no jargon.
