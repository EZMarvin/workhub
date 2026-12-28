# Workhub architecture

This is the agreed target design. M0 implements the local workspace and M1 adds opt-in private reviews. See the [delivery backlog](../../TASKS.md) for acceptance status and the [module boundaries](module-boundaries.md) for current operations.

## Runtime and ownership

| Boundary | Responsibilities | Technology |
| --- | --- | --- |
| Browser | Navigation, interaction, rendering, and presentation state | React, TypeScript, Vite, pnpm |
| Local service | Domain rules, approvals, authorization, REST, and event delivery | Python 3.13, FastAPI, Pydantic, asyncio, uv |
| Persistence | Module-owned data, migrations, search, and durable jobs | SQLite, SQLAlchemy, Alembic, FTS5 |
| Agent runtime | Capability discovery, assignments, cancellation, handoffs, and reconciliation | Python protocols and native CLI or SDK adapters |
| MCP | Consume scoped tools and expose permitted Workhub operations | Official Python MCP SDK, local stdio first, Streamable HTTP where needed |
| Credential Vault | Store secret values separately from workspace data | Replaceable OS secure store, macOS Keychain first |

The browser and MCP clients use the same application operations. A separate MCP entry point delegates to the local service; it does not start another scheduler or write to SQLite directly. The service can serve the built frontend without a separate frontend development server.

## Repository layout

```text
backend/
  pyproject.toml
  src/workhub/
    main.py
    tasks.py
    approvals.py
    database.py
  migrations/
  tests/
frontend/
  package.json
  src/
    generated/
    main.tsx
    Editor.tsx
    tasks.ts
  e2e/
docs/
AGENTS.md
Makefile
```

Create modules as features need them. Each module owns its rules and writes; other modules call its public operations. Keep platform adapters separate from the domain. Share accessible UI primitives and design tokens across features rather than building a second design system for the desktop shell.

## Data flow

1. The browser submits a command through a generated REST client. FastAPI validates the request; the owning module enforces scope, state transitions, and approvals.
2. The service persists the task, run, and required job state before dispatch. Jobs have priorities, schedules, concurrency limits, cancellation, and bounded retries. Workhub owns orchestration decisions, not a provider framework.
3. An adapter advertises supported operations. Missing capabilities produce an explicit fallback. Providers receive only authorized context; plan approval never grants permission to publish.
4. The browser receives progress over SSE. Reconnect using the last event ID, or reload the current snapshot if events have expired. Reconnecting never starts another run.
5. Before a shared write, recheck the target, revision, payload, and approval. If a response is lost, verify the outcome before considering a retry.

## Search

Start with FTS5, filters, exact identifiers, and a short-query fallback for mixed Chinese and English content. Add embeddings only after evaluating a representative set of queries. Compare hybrid and relationship-aware ranking against that baseline. Enforce source permissions before returning candidates or passing context to agents.

## Engineering contract

- Generate the TypeScript client from the backend's OpenAPI schema. Check for drift with `make check-contract`. Test SSE payloads and reconnection independently of the generated request client.
- Use `make setup`, `make dev`, `make test`, `make lint`, `make typecheck`, `make build`, and `make start`. See the [setup guide](../development/setup.md).
- Use Ruff and strict Pyright for Python, strict TypeScript for the frontend, pytest with temporary SQLite databases for backend tests, Vitest for UI behavior, and Playwright for browser workflows.
- Use fake agents and local MCP fixtures by default. Keep live checks opt-in and separate from automated tests. Do not use real credentials, paid model calls, or external writes in the default suite.
- Record ownership, scope, dependencies, acceptance criteria, and verification steps for each implementation task. Maintain repository instructions for human and agent contributors.
