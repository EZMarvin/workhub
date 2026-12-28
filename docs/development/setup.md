# Local setup

Use Python 3.13, Node.js with npm, and GNU Make. Run commands from the project root. `make setup` uses available `uv` or bootstraps it in `.tools/`, and always installs the pinned `pnpm` there. The first install needs package registry access. Dependencies live in `backend/.venv/` and `frontend/node_modules/`. Other targets stop with a hint when setup has not run.

| Command | Purpose |
| --- | --- |
| `make setup` | Install from both lockfiles |
| `make dev` | Build the React application, then serve it with Python source reload |
| `make build` | Refresh static frontend assets after frontend edits; reload the browser |
| `make start` | Serve an existing build without the reloader |
| `make demo` | Build and serve a simulated review workspace on port 8748 with a temporary database |
| `make generate` | Regenerate the OpenAPI client types after a deliberate API change |
| `make check` | Verify the contract, lint, type check, run tests, build and exercise Chrome or Chromium |

The default address is `http://127.0.0.1:8747`. Set `PORT` to change the port or `WORKHUB_DB` to an absolute path to use a different database. Migrations run on startup. Stop with `Ctrl+C`. Do not bind to a public interface. The service is not installed as a login item.

## Choose the local Codex CLI

By default the service resolves `codex` on `PATH`. To select a trusted, already installed build for this process, set `WORKHUB_CODEX_BIN` to the absolute executable path. There is no automatic fallback. The **Codex CLI** panel on the reviews page lists installed builds with a copyable launch command, and each path and version must pass **Test Codex** before it can review. On the Mac used for M1, the following build passed live verification while the standalone CLI reported an invalid session:

```sh
WORKHUB_CODEX_BIN=/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex make start
```

Use `make dev` instead of `make start` if the frontend is not built yet. The override does not change system settings or read-only review restrictions.
