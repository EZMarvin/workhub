# Verification

Run `make check`, or `python make.py check` without Make. On macOS and Windows the browser tests use installed Google Chrome when available. Otherwise run `frontend/node_modules/.bin/playwright install chromium` first. Playwright reserves `127.0.0.1:18747`, uses a temporary SQLite database and never reuses a running service. No account or paid API is needed.

For a narrower check use `make check-contract`, `make lint`, `make typecheck`, `make test`, or `make e2e`. The contract check compares current OpenAPI output against the committed TypeScript definitions without rewriting them.

## Recorded Codex streams

The suite replays sanitized Codex CLI event streams from `backend/tests/fixtures/codex/`. The file name records the CLI version and the expected outcome: `draft`, `rejected` or `failed`. Record one after installing a new CLI version, with explicit approval because it makes one model call with the synthetic sample:

```sh
cd backend && PYTHONPATH=src .venv/bin/python tests/record_codex.py --send-synthetic-sample
```

On Windows the interpreter is `.venv\Scripts\python.exe` and `PYTHONPATH` is set with `$env:PYTHONPATH='src'`. Set `WORKHUB_CODEX_BIN` to record a specific build. Only event and item types, numbers, known notice prefixes, the rejected-session marker and the answer to the synthetic sample are kept; other text is replaced with `<redacted>`. Review the file before committing it.

## M1 acceptance

The default suite exercises the M0 migration, native command fixtures, in-memory MCP, synthetic credentials, and a fully simulated private review. Browser coverage reloads a tab and opens a second one while asserting a single dispatch. [Live checks](private-reviews.md) require a separately authorized account and PR and are not part of the default suite.

## M0 manual acceptance

1. Use a disposable workspace: `WORKHUB_DB="$PWD/.cache/manual.sqlite3" make dev`. Open the local URL and press `C`.
2. Create `Review 支付迁移` with the description `Check PAY-124`, a project, a source link, high priority, and today's date. Verify it appears under Today and the project.
3. Close the tab, stop the service, and restart with the same command. Verify the task ID, details, and history remain. Search for `支付` and `pay-124` separately.
4. Open the task in two tabs. Save a change in the first; the second must reject its stale update. Reload, then complete and reopen the task. Check the history.
5. Request deletion and choose **Keep task**. Verify it remains. Repeat and confirm deletion of the disposable task. Refresh to verify it stays deleted.
6. Repeat navigation at phone width and in dark mode. No external agent or integration should be selectable.
