# Keep local state, search, and durable jobs in SQLite

The first workstation serves one user on one Mac. Use SQLite for transactional state, FTS5 search, and a persistent job queue instead of requiring a separate database server, search service, and broker. Revisit this decision if measured contention or distributed execution justifies the operating cost.

## Consequences

- Keep database transactions short. Do not hold a write transaction while waiting for a model, an external service, or the user.
- Persist job and run identity independently of browser connections. Recovering a job must not silently repeat an external action with an unknown outcome.
- Only opaque credential references belong in the workspace database. Secret values stay in the separate secure store.
