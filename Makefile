# MetroGoose. Run `make` to list the commands.
#
# Needs Docker, uv, Node 20+ and poppler (brew install poppler).
# Ports can be changed for one run: make dev API_PORT=8001 WEB_PORT=5174

SHELL := /bin/bash
.DEFAULT_GOAL := help

API_PORT ?= 8000
WEB_PORT ?= 5173

PY      := .venv/bin/python
PY_DEPS := backend/.venv/.deps
JS_DEPS := frontend/node_modules/.deps

.PHONY: help setup install dev api web db stop migrate migration seed import import-check categorise test build check backup

help: ## List the commands
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "  make %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# --- First time ---

setup: .env install db migrate seed ## First-time setup: settings, dependencies, database, tables, reference data
	@command -v pdftotext >/dev/null || echo "Note: poppler is missing. Install it with: brew install poppler"
	@echo "Ready. Run 'make dev' and sign in. A new household is set up in the app; to load one from a file instead, see household.example.json."

install: $(PY_DEPS) $(JS_DEPS) ## Install backend and frontend dependencies

.env:
	@cp .env.example .env
	@echo "Created .env. Set POSTGRES_PASSWORD (also inside DATABASE_URL), SECRET_KEY, SEED_USERS and SEED_PASSWORD, then run the command again."
	@exit 1

# Reinstalled only when the dependency lists change.
$(PY_DEPS): backend/pyproject.toml
	cd backend && { test -d .venv || uv venv --python 3.13; } && uv pip install -r pyproject.toml --group dev
	@touch $@

$(JS_DEPS): frontend/package.json frontend/package-lock.json
	cd frontend && npm install
	@touch $@

# --- Run ---

dev: install db migrate ## Run everything: database, API and web app. Ctrl-C stops the API and web app
	@echo "Web app: http://localhost:$(WEB_PORT)   API docs: http://localhost:$(API_PORT)/docs"
	@$(MAKE) --no-print-directory -j2 api web

api: $(PY_DEPS) ## Run only the API, reloading on change
	cd backend && $(PY) -m uvicorn app.main:app --reload --port $(API_PORT)

web: $(JS_DEPS) ## Run only the web app
	cd frontend && VITE_API_TARGET=http://localhost:$(API_PORT) npm run dev -- --port $(WEB_PORT)

db: .env ## Start the database and wait until it is ready
	@docker compose up -d --wait db

stop: ## Stop the database. The data is kept
	docker compose stop

# --- Data ---

migrate: $(PY_DEPS) db ## Create or upgrade the tables
	cd backend && $(PY) -m app.cli migrate

migration: $(PY_DEPS) db ## Write a migration after editing models.py: make migration m="what changed"
	@test -n "$(m)" || { echo 'Usage: make migration m="what changed"'; exit 1; }
	cd backend && $(PY) -m alembic revision --autogenerate -m "$(m)"

seed: $(PY_DEPS) db ## Add the starting data, data/household.json if there is one, and the first users. Safe to run again
	cd backend && $(PY) -m app.cli seed

import: $(PY_DEPS) db ## Import every PDF in data/statements and data/receipts
	cd backend && $(PY) -m app.cli import-folder

import-check: $(PY_DEPS) db ## Show what an import would do, without saving
	cd backend && $(PY) -m app.cli import-folder --dry-run --no-ai

categorise: $(PY_DEPS) db ## Send uncategorised rows and products to the AI
	cd backend && $(PY) -m app.cli categorise

backup: db ## Save the database to metrogoose-<date>.sql.gz
	@set -o pipefail; out=metrogoose-$$(date +%F).sql.gz; \
	docker compose exec -T db sh -c 'pg_dump -U "$$POSTGRES_USER" "$$POSTGRES_DB"' | gzip > $$out && echo "Saved $$out"

# --- Checks ---

test: $(PY_DEPS) db ## Run the backend tests. Pass options with ARGS: make test ARGS="-k ledger"
	cd backend && $(PY) -m pytest $(ARGS)

build: $(JS_DEPS) ## Build the web app. Must finish with no errors
	cd frontend && npx vite build

check: test build ## Run the tests and the web build
