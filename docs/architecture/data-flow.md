# Data flow

## Personal tasks

1. The browser loads a task snapshot from the loopback service. Text search, view selection, sorting and priority filters run locally on that snapshot.
2. On save, FastAPI validates the fields. The tasks module checks the current version, records the change, and commits before returning the new revision. Conflicting updates require a refresh, not a blind retry.
3. A deletion request binds one task revision to one confirmation for five minutes. Denial invalidates it. Approval consumes it and deletes the task and its history in one transaction. A stale revision cannot be deleted with an older confirmation.
4. Expiry is enforced on each decision, regardless of cleanup timing. A service-owned background loop removes expired requests even without a browser. Shutting down the service stops that loop.

There is no remote sync, live push, or agent execution in M0. A local confirmation prevents accidental deletion; it is not proof of identity against other processes on the same computer.

## M1 private reviews

1. Loading the workspace reads local snapshots only. Explicit account and inbox commands use the selected GitHub CLI login. Import accepts only a previously offered revision. The task and source snapshot are created together; the same account, PR, base and head reuse a task.
2. An explicit start binds the selected head and current snapshot sequence to a new run ID. The service first requires a passed test for the selected Codex path and version, then commits the queued snapshot to SQLite before notifying its single in-process worker. The browser is not the worker. Run one service process per database.
3. The worker confirms the Codex build is unchanged, rechecks account and revision around the patch read, validates limits, and sends the selected file patches with the PR description and recent visible conversation comments to Codex on stdin. It does not send other task data. Context for a clarification includes the question and answer. No native logs, raw diff, discussion or answer field are stored as job inputs; model output may still refer to the supplied data. A rejected session marks the build's test failed.
4. SQLite holds the latest draft and up to 32 progress records per review task. SSE transmits the current record with a sequence ID. A stale cursor gets a replacement snapshot. Startup marks queued or active work interrupted rather than replaying it. A retry is a new, explicitly approved attempt.
5. The task remains open independently of run status. Active work must be cancelled before deletion. Deleting the task removes its local review snapshot through a foreign key. Nothing in M1 posts, edits, or votes on GitHub.
