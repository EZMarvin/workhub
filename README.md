# Workhub

A personal, local-first workstation with task management and an opt-in GitHub review workspace. It starts empty; no demo tasks are inserted into your workspace.

## Run locally

Use Python 3.13 and Node.js with npm. From the project root:

```sh
make setup
make dev
```

On Windows, or anywhere without Make, run `python make.py setup` and `python make.py dev`. Every `make <target>` in these guides has the same `python make.py <target>` form. See [Windows](docs/development/setup.md#windows) for the differences and what is still unverified.

Open <http://127.0.0.1:8747>. Press `C` to create a task, `Cmd+K` or `Ctrl+K` to search across views, and `?` for shortcuts. Select a task to edit its details or inspect history. Project names are created by assigning them to tasks. The check circle completes or reopens a task.

The single-user database is `.workhub/workspace.sqlite3`. Stop the service before copying it. Do not store secrets in task text, review input, or source URLs. The local service assumes a trusted machine and is not a multi-user authentication boundary.

## Private reviews

- **Offline:** `make demo` starts a separate temporary workspace at <http://127.0.0.1:8748/#reviews>. Click **Try demo → Load requests → Create review task**. Confirm and start the simulated review. Stopping the demo discards its database.
- **Live (opt-in):** <http://127.0.0.1:8747/#reviews> uses the current GitHub CLI account only after you click **Check account**. Check the account before loading requests. Importing a PR saves its metadata locally. Each Codex build must first pass **Test Codex**, which sends only a synthetic patch. Running a review is a separate, explicit decision that transmits the patches, PR description and recent comments for model processing. Nothing is published to GitHub.
- Read [the M1 runbook](docs/development/private-reviews.md) for limits and verified scope. If the default CLI rejects a session, see [selecting a Codex executable](docs/development/setup.md#choose-the-local-codex-cli).

## Project guides

- [Setup and commands](docs/development/setup.md) · [Verification](docs/development/testing.md) · [Agent workflow](docs/development/agent-workflow.md)
- [Vision](docs/product/vision.md) · [Requirements](docs/product/requirements.md) · [MVP scope](docs/product/mvp.md)
- [Roadmap](ROADMAP.md) · [Backlog](TASKS.md) · [Changelog](CHANGELOG.md)
- [Architecture](docs/architecture/overview.md) · [Decisions](docs/adr/) · [Glossary](GLOSSARY.md)
