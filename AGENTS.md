# Workhub contributor guide

- Work on the approved milestone in `TASKS.md`. Use `ROADMAP.md`, `GLOSSARY.md`, and `docs/adr/` for context. Use English for repository material and UI copy.
- Keep the Python service authoritative for validation, permissions and persistence. Route mutations through the owning module. Do not edit generated TypeScript by hand; use `make generate` and `make check-contract`.
- Test changes with temporary databases and offline fixtures. Never use personal workspace data, live accounts or agent sessions in the default suite. Keep credentials outside source, memory, logs and ordinary exports.
- Run focused tests, then `make check`. Report any unverified operations and update the backlog only for accepted criteria. Follow `docs/development/agent-workflow.md` and stop for review before the next milestone.
- Do not publish, push, deploy, access live integrations, or perform destructive cleanup without explicit authorization.
