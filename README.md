# MetroGoose

Household money: where it comes from and where it goes. Upload CommBank statements and Coles receipts as PDF; MetroGoose reads them, checks they add up, categorises every row and shows the result.

- **Money:** overview with a money-flow chart, income, expenses by category and merchant, every bank transaction, bank accounts.
- **Planning:** weekly run-rate (fixed and variable), bills and a balance projection, cost estimator, savings brought in and one-time costs.
- **Coles spending:** receipts down to the item, bound to the bank payment that paid for each one.
- **Data:** PDF import, and a review queue for anything categorised automatically.

One install serves one household. It reads CommBank transaction listings and Coles in-store receipts, in Australian dollars.

## Run it

You need Docker (OrbStack or Docker Desktop), Python 3.12+ with [uv](https://docs.astral.sh/uv/), Node 20+ and poppler (`brew install poppler`).

```bash
make setup      # first time. Creates .env: set POSTGRES_PASSWORD, SECRET_KEY, SEED_USERS, SEED_PASSWORD, then run it again
make dev        # database, API and web app: http://localhost:5173
```

`make setup` installs both halves, starts PostgreSQL 16 on localhost:5432, creates the tables and adds the starting data: the built-in categories, tagging rules for national chains, the Coles product catalogue and the first sign-ins. `make dev` is all you need after that; Ctrl-C stops it and `make stop` stops the database.

Run `make` on its own to list every command. Each one is a line or two in the [Makefile](Makefile), if you would rather run the steps by hand.

Sign in with an email from `SEED_USERS` and the `SEED_PASSWORD` in `.env`. Change the password under **Settings > Household**, or with `python -m app.cli set-password <email>`.

The API documents itself at http://localhost:8000/docs.

## Setting up your household

A new install starts empty. The Overview shows a checklist until the required steps are done:

1. Add the people in the household, under **Settings > Household**.
2. Add each bank account, by the last 4 digits of its account number.
3. Import a bank statement.
4. Add regular income, under **Bills and projections**.
5. Add rent and regular bills.

Optional: choose where averages start, import a Coles receipt, switch on AI.

### From a file

If you would rather write it down once, copy [household.example.json](household.example.json) to `data/household.json` and change it. `make setup` and `make seed` load it. It can hold your people, accounts, your own names for the built-in categories, extra categories, tagging rules, bills, regular income, settings and Coles stores. Every part is optional.

- Rows that already exist are never changed, so it is safe to run again.
- Your rules are tried before the starter rules.
- `data/` is not in git, so the file stays private.

## Everyday use

1. Download the transaction listing PDF from NetBank or the CommBank app, and your Coles receipts.
2. Open **Import**, drop the PDFs in, and press **Import**. "Check first" shows what would happen without saving.
3. Open **Review** if the badge shows a number. Confirm or correct what was categorised automatically. Each answer is saved as a rule.

Statements may overlap and a file can be uploaded twice: rows already loaded are skipped. A statement whose running balance does not reconcile, or a receipt that does not add up to its printed total, is rejected whole with the reason.

`make import` imports every PDF placed in `data/statements` and `data/receipts`.

### One payment, several things

An Amazon, Kmart or Temu payment often covers several items. Open the payment in **Transactions** and list them under **What was bought**, each with its own category. Category totals then follow the items; the merchant page still shows the full payment. Anything left unassigned stays in the payment's own category.

### AI categorisation

Put your key in `.env` as `ANTHROPIC_API_KEY` and restart the API. Rules and the product catalogue handle everything already known; the AI is asked only about bank descriptions no rule matches and products seen for the first time. It is sent the description text (and money in or out) or the printed product name and size, plus the town or region if you set one. Amounts, balances, account numbers and whole statements are never sent. Every suggestion is applied and flagged in Review. Without a key the app works the same, and unknown rows wait in Review as uncategorised. `ANTHROPIC_MODEL` picks the model (default `claude-opus-5-5`).

## How the numbers work

- **Savings brought in** from elsewhere are money in but never income.
- **Transfers between the household's own accounts** are left out of income and expenses.
- **One-time costs** are kept out of averages and projections. A category or a single payment can be marked one-time.
- **Averages** start on the date you choose, and each account is averaged over the weeks its own statements cover.
- **Receipts newer than the bank data** count as provisional grocery spending, then link to their bank row when the statement arrives, so nothing is counted twice. They are left out of the weekly averages.
- **Money in that no rule recognises** is a refund. Money out that no rule recognises waits in Review.

Categories, rules and these settings can all be changed in the app. Built-in categories can be renamed.

## Layout

```
backend/            FastAPI + SQLAlchemy + Alembic
  app/models.py       the tables
  app/parsers/        CommBank statement and Coles receipt readers
  app/services/       importer, tagging rules, receipt matching, AI, ledger (every figure)
  app/api/            the endpoints, one file per area
  app/seed/           built-in categories, starter rules and the Coles product catalogue
  app/cli.py          migrate, seed, import, set-password, categorise
  alembic/            database migrations
  tests/              pytest, on a made-up household in a separate test database
frontend/           Vue 3 + Vite + Tailwind 4, built on a UI kit
  src/components/ui/  the kit (plus SankeyChart, added for MetroGoose)
  src/pages/          money, planning, spending, data, settings
data/               your PDFs and household.json (never in git)
docs/               requirements (PRD), architecture and AWS notes
household.example.json   a sample household file
docker-compose.yml  PostgreSQL (and, with --profile app, the API and web app in containers)
Makefile            every command: setup, dev, import, test, backup
```

## Changing the database

Tables are Python classes in `backend/app/models.py`. After editing them:

```bash
make migration m="what changed"   # writes the migration
make migrate                      # applies it
```

## Tests

```bash
make test       # 33 tests; uses the metrogoose_test database, never the real one
make build      # the web build; must finish with no errors
make check      # both
```

## Backup

Everything lives in PostgreSQL and the `data/` folder.

```bash
make backup     # saves the database to metrogoose-<date>.sql.gz
```

See [docs/PRD.md](docs/PRD.md) for every feature in detail, [docs/architecture.md](docs/architecture.md) for the data model and [docs/aws-deployment.md](docs/aws-deployment.md) for hosting.
