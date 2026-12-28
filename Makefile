export UV_CACHE_DIR := $(CURDIR)/.cache/uv
export PYTHONPATH := $(CURDIR)/backend/src
export PORT ?= 8747
export WORKHUB_DB ?= $(CURDIR)/.workhub/workspace.sqlite3
BIN = backend/.venv/bin
PNPM_VERSION = 11.25.0
export PATH := $(CURDIR)/.tools/bin:$(CURDIR)/.tools/node_modules/.bin:$(PATH)
WEB = env pnpm --dir frontend

.PHONY: setup tools dev start demo build generate check-contract lint typecheck test e2e check

setup:
	@command -v uv >/dev/null || (python3.13 -m venv .tools && .tools/bin/python -m pip install uv==0.14.0)
	@test "$$(.tools/node_modules/.bin/pnpm --version 2>/dev/null)" = "$(PNPM_VERSION)" || npm install --prefix .tools pnpm@$(PNPM_VERSION) --no-audit --no-fund
	env uv sync --directory backend --locked --python 3.13
	$(WEB) install --frozen-lockfile --store-dir "$(CURDIR)/.pnpm-store"

tools:
	@test -x $(BIN)/python && test -x .tools/node_modules/.bin/pnpm && test -d frontend/node_modules \
		|| { echo "Local tools are missing. Run 'make setup' first." >&2; exit 1; }

generate: tools
	$(BIN)/python -m workhub --schema frontend/openapi.json
	$(WEB) run generate

check-contract: tools
	$(BIN)/python -m workhub --schema frontend/openapi.json
	$(WEB) run generate --check

lint: tools
	$(BIN)/ruff check backend
	$(BIN)/ruff format --check backend
	$(WEB) run lint

typecheck: tools
	cd backend && ../frontend/node_modules/.bin/pyright
	$(WEB) run typecheck

test: tools
	cd backend && .venv/bin/pytest -q
	$(WEB) run test

build: tools
	$(WEB) run build

start:
	$(BIN)/python -m workhub

dev: build
	cd backend && .venv/bin/python -m workhub --reload

demo: build
	DEMO_PORT=8748 $(BIN)/python backend/tests/browser_server.py

e2e: build
	$(WEB) run e2e

check: check-contract lint typecheck test e2e
