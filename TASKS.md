# Workhub delivery backlog

These are development tasks for building Workhub, not the user's live work inbox. See the [architecture](docs/architecture/overview.md), [roadmap](ROADMAP.md), and [verification](docs/development/testing.md). Checked items are complete. M1 passed [live acceptance](docs/development/private-reviews.md) for a private draft. IDs are stable.

## Approved delivery order

Each row lists tasks in dependency order. The sections below group the same tasks by subject, not priority. M0 and M1 form the first private release. Each milestone requires review before starting the next.

| Milestone | Exit condition | Task IDs in delivery order |
| --- | --- | --- |
| M0 · Local workstation | Create a task in the browser, restart the service, and recover it without any external account. | WH-57, WH-50, WH-02, WH-03 |
| M1 · Private review MVP | Turn one authorized GitHub review request into a private Codex draft. Reconnect without a duplicate run. No posting. | WH-01, WH-48, WH-51, WH-04, WH-58, WH-05 |
| M1.1 · Review hardening | Test the selected Codex CLI with synthetic data before sharing code, and review with the PR discussion as context. | WH-61, WH-62 |
| M2 · First approved write | Trace one explicitly approved comment on a test PR; reject stale or duplicate submissions. | WH-39, WH-06 |
| M3 · Agent workspace | Switch agents, hand off context, and track a task independently of its runs. | WH-22, WH-30, WH-15, WH-16, WH-17, WH-18, WH-19, WH-52, WH-53, WH-49 |
| M4 · Daily workstation | Triage grouped updates, read a briefing, and ask sourced questions across connected tools. | WH-40, WH-07, WH-08, WH-09, WH-10, WH-41, WH-59, WH-11, WH-12, WH-45, WH-23, WH-24, WH-25, WH-26, WH-27, WH-29, WH-32 |
| M5 · Knowledge and memory | Inspect evidence, correct memory, and evaluate retrieval quality. | WH-13, WH-28, WH-42, WH-43, WH-44, WH-46, WH-47, WH-60 |
| M6 · Coordinated automation | Run bounded multi-agent plans and reusable workflows with scoped approvals. | WH-14, WH-31, WH-33, WH-20, WH-34, WH-35, WH-36, WH-38, WH-37, WH-21 |
| M7 · Portability and desktop | Restore a workspace, add the optional shell, and assess remote access without enabling it. | WH-54, WH-55, WH-56 |

## First usable workflow

An unavailable secondary agent is a recorded finding, not a blocker for the Codex workflow. Use fixtures to demonstrate the flow offline, then separately verify the read-only path with a user-authorized PR. A simulated result does not count as a live review. Publication belongs to M2.

- [x] **WH-01 — Verify native agent capabilities** · Depends on: none
  - [Capability inventory and fallbacks](docs/development/agent-capabilities.md) recorded for all four surfaces. Verified Codex start and observation live. Other controls and agents retain their explicit evidence levels.
  - Record tested support for Codex, Claude Code, Claude, and Grok Build: start, observe, interrupt, resume, discover external sessions, request input, and report costs. Distinguish verified, unavailable, unsupported, and untested operations. Document the supported fallback for each gap.
- [x] **WH-02 — Create and reopen a local task** · Depends on: WH-50
  - From the browser, create a task with an objective, optional project, and source links. Edit it, reopen it after a local service restart, and verify that its identity and history survive without an agent session.
- [x] **WH-03 — Define the execution and approval boundary** · Depends on: WH-02
  - Demonstrate that authorized reads and private drafts can proceed, while sending, publishing, or modifying shared work requires approval. Denial, changed payloads, and repeated submissions must not cause an unauthorized or duplicate action. Never weaken native controls.
- [x] **WH-04 — Read a GitHub review request** · Depends on: WH-51
  - M1: verified the live inbox and an existing user-imported task against GitHub, including account, author, source link, head, base, and file count. No duplicate task created.
  - Use an authorized connection to show a real review request, its author, current revision, and original link. Create a task from it without retyping the context. Show unavailable access distinctly from an empty inbox.
- [x] **WH-05 — Run a private Codex review** · Depends on: WH-01, WH-03, WH-04, WH-58
  - M1: live revision check, dispatch, progress, reconnect, persistence, and pinned source reference passed. No duplicate dispatch or external post. Cancellation and clarification were exercised offline.
  - Start a read-only review from the task. Show progress, input requests, cancellation, failure, and the final draft with file references. Reopening the tab must not start a second run. No review is published.
- [ ] **WH-61 — Diagnose and test the Codex CLI before a review** · Depends on: WH-05
  - Show the selected Codex CLI path and version and other installed builds with a copyable launch command. Never switch builds automatically. After explicit confirmation, test the selected build with a synthetic patch. Block private reviews until the current path and version pass; a rejected session or a changed build requires a new test. Replay recorded, sanitized CLI event streams in the default suite.
- [ ] **WH-62 — Review with the PR discussion as context** · Depends on: WH-05
  - Send the PR description and recent conversation comments with the patches as untrusted context, within fixed size limits. Skip hidden comments, mark truncation, and show what was included. Findings must still cite shown patch lines.
- [ ] **WH-06 — Review and approve a GitHub comment** · Depends on: WH-05, WH-39
  - Preview the exact repository, PR, revision, and text. Allow editing or rejection. Require fresh approval after a revision change. Verify one approved post against a test target and show its source link.

## Daily workstation

- [ ] **WH-07 — Connect Slack and Gmail** · Depends on: WH-51
  - Retrieve an authorized thread from each source through its available integration, including MCP where supported. Preserve participants, timestamps, and links. Verify that disconnecting one source does not break the other.
- [ ] **WH-08 — Connect Jira and Confluence** · Depends on: WH-51
  - Retrieve a ticket and a linked decision page. Preserve status, owner where available, and source links. Report missing access without inferring the contents of a restricted page.
- [ ] **WH-09 — Connect Google Docs and Sheets** · Depends on: WH-51
  - Retrieve a document section and a spreadsheet range. Cite the document and the specific sheet and range in answers. Show when a refresh fails rather than silently presenting stale values as current.
- [ ] **WH-10 — Group evidence by project** · Depends on: WH-04, WH-07
  - Relate a PR and Slack thread to the same project, distinguish a similarly named unrelated project, and let the user correct the grouping. Refreshing must preserve the correction and avoid duplicates.
- [ ] **WH-11 — Prepare a prioritized daily briefing** · Depends on: WH-10
  - Summarize changes since the previous visit, explain why each item needs attention, and link to original evidence. Show last refresh and partial coverage. Verify catch-up after the Mac sleeps.
- [ ] **WH-12 — Answer questions across sources** · Depends on: WH-08, WH-09, WH-10
  - Answer “What changed and who needs to act?” from linked evidence. Cite claims, flag a disagreement between sources, and state what is unknown. Allow a follow-up to become a task.
- [ ] **WH-13 — Manage persistent memory** · Depends on: WH-12
  - Retain a decision across sessions, distinguish it from an inference and a source fact, and let the user inspect, correct, or remove it. Verify that removed memories and revoked source content are not reused in later answers.
- [ ] **WH-14 — Extend approved actions beyond GitHub** · Depends on: WH-06, WH-07, WH-08, WH-09
  - Demonstrate a Slack reply, Gmail reply, Jira update, and document or sheet edit on test targets where supported. Preview recipients or destination and exact changes. Record each outcome separately so retrying a partial failure never repeats successful writes.

## Agent collaboration

- [ ] **WH-15 — Add Claude Code, Claude, and Grok Build** · Depends on: WH-05
  - Verify a coding assignment and a non-coding assignment such as drafting a project update. Expose only supported controls for each agent. If native execution is unavailable, offer a prepared handoff without claiming the task ran.
- [ ] **WH-16 — Build the unified agent inbox** · Depends on: WH-15
  - Show active, waiting, completed, and failed work across agents. Discover an externally started session where supported, link it to a task, and resume it or open the native tool without duplicating it.
- [ ] **WH-17 — Hand off a task between agents** · Depends on: WH-15
  - Start an investigation with one agent and continue with another. Preview the objective, evidence, decisions, outputs, and open questions. Exclude unrelated or unauthorized content and preserve the history of both runs.
- [ ] **WH-18 — Route assignments with manual override** · Depends on: WH-15
  - Recommend an available agent using task type, repository preferences, permissions, and known cost constraints. Explain the choice, show unknown costs, and honor a manual override without silently substituting another agent.
- [ ] **WH-19 — Isolate local coding work** · Depends on: WH-05
  - Edit and test in an authorized, isolated worktree. Verify the user's existing changes remain untouched. Show the diff and test outcome; require approval before pushing or opening a PR and explicit confirmation for destructive cleanup.
- [ ] **WH-20 — Coordinate multiple runs** · Depends on: WH-17, WH-18, WH-19
  - Demonstrate independent tasks, a sequential handoff, competing solutions, and a divided feature. Keep concurrent edits isolated, show failures per run, and let the user compare outputs before accepting a result. Default to one agent.
- [ ] **WH-21 — Scope recurring approvals** · Depends on: WH-11, WH-14, WH-37
  - Configure, inspect, pause, and revoke a recurring workflow with a fixed action and destination. Verify an out-of-scope change requires new approval and that merges, deployments, deletions, and irreversible actions still require explicit confirmation.

## Workstation experience

- [ ] **WH-22 — Build the keyboard-first workspace shell** · Depends on: WH-02
  - M0: task navigation, project filters, editor, shortcuts, responsive sidebar and themes shipped. Resizable panels and navigation for future modules remain open.
  - Navigate Home, Inbox, Tasks, Projects, Agents, Workflows, Memory, and Sources without a mouse. Verify visible focus, light and dark modes, and resizable, collapsible panels that leave the main content usable.
- [ ] **WH-23 — Triage a unified inbox** · Depends on: WH-10, WH-22
  - Group six related updates into one prioritized inbox item, retain all six originals, and let the user split a mistaken grouping. Support Done, Snooze, Dismiss, Create Task, Delegate, and Reply. Route delegation and replies through existing permission checks.
- [ ] **WH-24 — Capture personal commitments** · Depends on: WH-23
  - Detect a promise in a conversation and show the evidence, proposed due date, and reason outside the confirmed task list. Support Accept, Edit, Dismiss, and Delegate. Verify that automatic creation requires an opt-in rule and repeated scans do not duplicate a task. Allow a personal task with no external ticket.
- [ ] **WH-25 — Assemble the attention-first Home page** · Depends on: WH-11, WH-16, WH-22
  - Show Needs You, Daily Briefing, My Focus, Running Agents, and Recent Activity in that order. Surface pending decisions, approvals, and agent questions before routine activity. Let the user select today's tasks and return to a waiting run directly.
- [ ] **WH-26 — Add a context-aware assistant** · Depends on: WH-12, WH-15, WH-22
  - Open the assistant on any page, inspect its proposed context, add multiple references, exclude an item, and switch agents. Verify the excluded item and unauthorized content are absent from the request.
- [ ] **WH-27 — Add a global command palette** · Depends on: WH-22
  - Open with Command-K from any page. Exercise search, natural-language task capture, a slash command, and a quick action. Confirm that invoking an action by keyboard cannot bypass approval.
- [ ] **WH-28 — Assemble a persistent project workspace** · Depends on: WH-13, WH-16, WH-26
  - Show an overview and AI summary alongside tasks, decisions, discussions, documents, PRs, agent sessions, timeline, and memory. Switch between similarly named projects and verify that assistant context follows the selected project without carrying unrelated material forward.
- [ ] **WH-29 — Deliver notifications without the browser tab** · Depends on: WH-11, WH-16, WH-23
  - Route critical events to macOS, waiting requests to a badge with optional desktop alerts, important updates to Inbox, and informational updates to the briefing. Keep low-value updates searchable in the archive. Test Focus Mode, Do Not Disturb, and denied notification permission.

## Task lifecycle and orchestration

- [ ] **WH-30 — Track task and run states independently** · Depends on: WH-05
  - Exercise Backlog → Ready → In Progress → Needs Review → Done, including Blocked, resumption, rework, and cancellation from any open state. Separately exercise Queued, Running, Waiting for Input, Succeeded, Failed, and Cancelled for a run. A successful run must not close a task awaiting review.
- [ ] **WH-31 — Assign subtasks and verify completion** · Depends on: WH-30
  - Keep the user accountable for a task split between manual and agent assignments. Prevent dependent steps from starting early. Let the user edit AI-proposed acceptance criteria and confirm completion by default. Demonstrate opt-in automatic completion only for a low-risk task with objectively verified criteria.
- [ ] **WH-32 — Link tasks to Jira and GitHub without mirroring** · Depends on: WH-04, WH-08, WH-30
  - Link several tickets, issues, and PRs to one task. Closing one ticket prompts a review rather than closing the task. Completing the task suggests an external update. Test project-specific sync rules against approval requirements and prevent update loops.
- [ ] **WH-33 — Select an orchestrator or assign directly** · Depends on: WH-18, WH-30
  - Switch the coordinating model, then bypass it for a direct assignment. Exercise Ask, Plan, Execute, Autopilot, Compare, and Review. Default to Ask or Plan without performing changes to the work under discussion. Demonstrate that Autopilot cannot override approvals.
- [ ] **WH-34 — Preview and edit complex execution plans** · Depends on: WH-20, WH-31, WH-33
  - Edit steps, dependencies, agents, and stop conditions before starting. Display estimated cost or Unknown and highlight actions requiring approval. Surface conflicting results instead of silently choosing one. Verify that approving a plan does not authorize publishing its output.
- [ ] **WH-35 — Intervene in a running assignment** · Depends on: WH-16, WH-17, WH-30
  - Exercise live output, pause, resume, cancellation, revised goals, additional context, reassignment, step replay, and manual takeover where supported. Show explicit alternatives for unsupported controls. Replaying a step must not repeat a completed external write.
- [ ] **WH-36 — Enforce execution limits and show usage** · Depends on: WH-20
  - Configure concurrency, queueing, timeouts, and daily budgets. Verify that excess work queues, timed-out work is surfaced, and a known exhausted budget prevents new paid work. Report per-agent run counts, token usage, and costs; show unavailable measurements as Unknown, never zero.
- [ ] **WH-37 — Define and trigger reusable workflows** · Depends on: WH-03, WH-22
  - Create a workflow from natural language, inspect and edit it visually, dry-run without external changes, and disable it. Test manual, scheduled, event-driven, and conditional triggers. Creating a workflow grants no recurring write approval.
- [ ] **WH-38 — Bound recovery and reconcile uncertain outcomes** · Depends on: WH-35, WH-36
  - Default to at most two automatic recovery attempts within time, cost, and scope limits. Test a temporary outage, a failing test, and missing authorized context. Suggest alternatives for unavailable agents; stop on denied permissions or conflicting requirements. Verify an ambiguous write before retrying and ask the user if its outcome remains unknown.
- [ ] **WH-39 — Trace decisions and actions with minimal retention** · Depends on: WH-03
  - Show trigger, timestamp, actor, evidence references, approval when applicable, and result for important operations. Explain a suggested task, routing choice, workflow action, and rejected write without retaining full sensitive payloads. Verify expiry under a configurable retention policy.

## Knowledge, memory, and intelligence

- [ ] **WH-40 — Scope collection and backfill history** · Depends on: WH-03, WH-48
  - Default to relevant assignments, mentions, conversations, and selected resources. Support per-source inclusions and exclusions, including private conversations. Prioritize seven days, backfill through day 30 without blocking use, and fetch older material on demand or for selected projects. Respect source limits and revocations.
- [ ] **WH-41 — Combine local retrieval with live checks** · Depends on: WH-40, WH-10
  - Retrieve a cross-source summary locally, then detect a newer source revision before reporting current status, making a consequential recommendation, or acting. Show coverage and verification times. Do not act on an unverified prerequisite or reuse revoked content.
- [ ] **WH-42 — Relate people and work across sources** · Depends on: WH-41
  - Connect a person, ticket, PR, document, and discussion. Distinguish explicit links from inferred links. Match verified identities, keep namesakes separate, and preserve manual corrections. Limit the directory to professional roles and interactions.
- [ ] **WH-43 — Classify and confirm memories** · Depends on: WH-13, WH-48
  - Cover preferences, project knowledge, decisions, commitments, working patterns, and lessons learned. Save explicit requests and sourced facts with attribution. Confirm inferred preferences and important conclusions first. Exclude sensitive personal material by default and direct intentional credential saves to the vault, never to memory.
- [ ] **WH-44 — Scope and version shared memory** · Depends on: WH-43, WH-17
  - Apply task, project, agent, and provider restrictions before handoff. Demonstrate a superseded decision with its earlier evidence and an unresolved conflict with both views. Verify removal or revoked access prevents retrieval through history as well as current memory.
- [ ] **WH-45 — Distinguish facts from inferences in answers** · Depends on: WH-12, WH-41
  - Cite work-related facts and label inferences, recommendations, and unknowns. Show verification time and missing evidence. Test a stale ticket contradicted by a later discussion without claiming that either resolves the conflict.
- [ ] **WH-46 — Surface actionable insights** · Depends on: WH-42, WH-45, WH-23
  - Identify a forgotten commitment, possible blocker, stale task, conflicting decision, overlapping effort, missing follow-up, and deadline risk in sample data. Show evidence, a short explanation, and a next action. Allow corrections and suppression of similar suggestions.
- [ ] **WH-47 — Make personalization inspectable and reversible** · Depends on: WH-43, WH-22
  - Show learned preferences for priorities, notifications, agent selection, summaries, focus hours, and workflow suggestions. Explain each preference and support editing or resetting it. Verify that learning never expands access or grants approval.

## Credential Vault

- [x] **WH-48 — Isolate secret storage from knowledge and activity** · Depends on: WH-03
  - Synthetic store tests only. No personal Keychain entry was read or written. The two native CLIs use their own authentication; the vault has no HTTP or agent interface.
  - Use a replaceable OS secure store, preferring macOS Keychain. With synthetic credentials, verify that a password, token, and API key can be deliberately saved and replaced without changing their references. Test that raw values never enter ordinary storage, indexes, prompts, handoffs, logs, error messages, or general exports. Do not import secrets from conversations or source scans.
- [ ] **WH-49 — Manage saved credentials separately** · Depends on: WH-48, WH-22
  - Support standalone and linked entries, labels, categories, expiry reminders, updates, and removal. Require fresh authentication for reveal or copy. Warn before removal affects a connection. Verify that an unavailable or removed credential prompts reconnection rather than falling back to memory or another account.

## Local architecture and integration boundaries

- [x] **WH-50 — Establish the local service and browser boundary** · Depends on: WH-57
  - Start one modular service without hosted Workhub infrastructure. Verify local-only access, reject untrusted browser origins, and demonstrate that closing and reopening the browser does not interrupt background work. Document module ownership and public operations.
- [x] **WH-51 — Register internal integration adapters** · Depends on: WH-03, WH-48
  - Demonstrate the same authorized read through test MCP and native adapters, with explicit capability and account selection. Verify that missing capabilities do not cause silent account switching or permission expansion. Add a test adapter without changing task logic or loading untrusted plugins.
- [ ] **WH-52 — Expose Workhub to local MCP clients** · Depends on: WH-03
  - Read a scoped task and submit an allowed task update from a local test client. Compare the result with the browser for the same permission scope. Verify that the client can request, but not grant, approval and cannot retrieve secret values or out-of-scope context.
- [ ] **WH-53 — Configure AI models independently of agents** · Depends on: WH-03
  - Assign different providers or models to summarization, extraction, embeddings, and orchestration without changing the assigned coding agent. Reject a provider outside the permitted data scope instead of silently routing to it.
- [ ] **WH-54 — Export and restore portable workspace data** · Depends on: WH-13, WH-37, WH-48
  - Round-trip permitted tasks, projects, workflows, knowledge, memory, and preferences through a versioned manifest into an empty workspace. Preserve links, exclude vault values and restricted material, and require reconnection before restored workflows can act.
- [ ] **WH-55 — Add an optional desktop shell** · Depends on: WH-22, WH-16
  - Reuse the browser experience, show agent status in the menu bar, and open the assistant with a global shortcut. Confirm that quitting the shell leaves the service running and does not start duplicate workers.
- [ ] **WH-56 — Evaluate remote access as a future capability** · Depends on: WH-50, WH-03
  - Document device authorization, revocation, approval boundaries, and offline or sleeping Mac behavior before enabling any remote access. Verify the initial release exposes no remote listener.

## Engineering and retrieval

- [x] **WH-57 — Bootstrap the Python and TypeScript workspace** · Depends on: none
  - Establish the [engineering contract](docs/architecture/overview.md#engineering-contract), including contributor instructions and a reproducible local setup. Generate a typed browser client for one FastAPI endpoint. Verify CI detects a changed contract and that the default checks require no live accounts.
- [x] **WH-58 — Persist run progress and reconnect the browser** · Depends on: WH-03
  - Run a fake agent through a SQLite-backed job and SSE stream. Test browser reconnection, an expired event cursor, cancellation, and service restart. Recover the same run or mark it interrupted; never dispatch it again just because the browser reconnected.
- [ ] **WH-59 — Search bilingual work history** · Depends on: WH-41
  - Verify FTS5, short-query fallback, exact ID matching, and source filters on fixtures containing `支付`, `支付迁移`, `Pull Request`, `#123`, and `PAY-124`. Confirm revoked material never appears in results.
- [ ] **WH-60 — Evaluate semantic and relationship-aware retrieval** · Depends on: WH-59, WH-42
  - Compare keyword results against embeddings, then hybrid ranking with relationships on the same labeled queries. Record relevance, latency, and local storage cost. Keep the keyword path available when embeddings are disabled or unavailable.
