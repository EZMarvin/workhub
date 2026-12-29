# Changelog

## Unreleased — M1.1 · Review hardening

- Added a Codex CLI panel with the selected build, other installed builds and copyable launch commands. Workhub never switches builds itself.
- Private reviews now require a passed synthetic test for the selected Codex path and version. A rejected session or a changed build requires a new test.
- Reviews include the PR description and up to 30 recent visible conversation comments as bounded, untrusted context. The timeline shows what was included.
- Added a recorder and replay tests for sanitized Codex CLI event streams.
- `make setup` installs the pinned `pnpm` in `.tools/`. Other targets explain when setup is missing.
- Prepared for native Windows: a `make.py` task runner replaces the POSIX-only Makefile recipes (`make <target>` still works), LF checkouts, Windows Codex discovery through `PATHEXT`, the system environment the CLI needs, process-tree termination, PowerShell launch commands and `Ctrl` shortcut labels. Not yet run on Windows; see [setup](docs/development/setup.md#windows).

## 0.2.0 — M1 · Private review verification

- Added an opt-in GitHub review inbox, revision-bound task imports, and a private Codex draft panel. No publishing route exists.
- Added SQLite review checkpoints, progress streaming, stop and clarification controls, and recovery without automatic redispatch. Review completion does not close a task.
- Added a temporary offline demo, a replaceable Keychain adapter, and tests using synthetic data and an in-memory MCP server. Verified the GitHub read path against an authorized review request.
- Recognize pre-turn diagnostics and nonfatal skills-budget and marketplace notices. Actual tool events, turn failures, and incomplete responses remain blocked. Report rejected sessions without exposing raw diagnostics.
- Added an explicit `WORKHUB_CODEX_BIN` override. Verified one private live draft, browser reconnection without duplicate submission, and a pinned source reference. Nothing was published.

## 0.1.0 — M0 · 2026-12-23

- Added a local task workspace with source links, optional project, priority, due date, status, revision history, filters, search, sorting, keyboard navigation, and two themes.
- Added migration-backed SQLite persistence, revision conflict detection, and expiring single-use delete confirmations. External writes are denied.
- Added an OpenAPI-derived client, reproducible setup, isolated browser tests, and a native agent capability inventory. No live agent runs or third-party connections were enabled.
