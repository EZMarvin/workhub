# Module boundaries

| Owner | Public responsibility | Verification |
| --- | --- | --- |
| `main.py` | Local-only HTTP boundary, static UI, service lifespan | Reject untrusted API origins and hosts; start without an account |
| `database.py`, `migrations/` | Engine creation and ordered upgrades | Migrate a new database and reopen it unchanged |
| `tasks.py` | Task fields, validation, history, edit conflicts and task writes | Create, edit and restart; reject stale versions |
| `approvals.py` | Policy, one-use deletion decisions, expiry and cleanup | Reject absent, stale, reused, mismatched and denied requests |
| `integrations.py` | Explicit account routing, native GitHub reads, bounded PR discussion and MCP listing adapter | No fallback; compare native fixtures with an in-memory MCP server; size limits and hidden comments |
| `vault.py` | Opaque references to a replaceable secure store | Synthetic save and rotation, sanitized failure, no browser endpoint |
| `review_api.py` | Local review views, opt-in account check, inbox, import and run controls | Require listed revisions, explicit confirmation and matching run IDs |
| `review_jobs.py` | Review state, serialized dispatch, progress stream and recovery | Duplicate submission, cancellation, missing cursor, interrupted run and deletion |
| `reviewer.py` | CLI selection and version, subprocess lifecycle, JSONL events, structured output and evidence validation | Local process fixture and recorded, sanitized CLI streams; no model calls in the default suite |
| `diagnostics.py` | Codex status, installed builds, synthetic test and the per-build test record that gates reviews | Gate before and after a test, build change, rejected session and restart |
| `frontend/src/` | Navigation, editor, filters, and presentation via typed HTTP requests | Vitest and Playwright on desktop and mobile |

The browser calls `GET /api/tasks`, `POST /api/tasks`, and `PUT /api/tasks/{id}?version=N`. For deletion it first calls `POST /api/tasks/{id}/deletion` with the version and then `POST /api/tasks/{id}/decision` with the returned request ID, version, and a boolean decision. See [data flow](data-flow.md).
