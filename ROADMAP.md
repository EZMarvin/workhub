# Workhub roadmap

The [backlog](TASKS.md) is the authoritative task and dependency list. These are release boundaries, not dates. Each milestone should be independently usable and pass its checks before review.

| Milestone | User outcome | State |
| --- | --- | --- |
| M0 | Plan local work, edit tasks, and recover history across restarts | Complete |
| M1 | Turn an authorized GitHub PR into a private Codex review draft | [Live acceptance passed](docs/development/private-reviews.md); ready for milestone review |
| M1.1 | Test the Codex CLI safely and review with PR discussion context | In progress |
| M2 | Approve one exact comment on a test PR | Planned |
| M3 | Switch agents and preserve task context | Planned |
| M4 | Triage cross-source work and ask questions with evidence | Planned |
| M5 | Inspect memory, relationships, and suggested follow-ups | Planned |
| M6 | Run coordinated workflows within limits | Planned |
| M7 | Restore portable data and reuse the UI on desktop | Planned |

Agent order: Codex, Claude Code, Grok Build, Claude, then other providers. Source order: GitHub, Slack, Jira, Gmail, Google Docs, Confluence, Google Sheets. Implement authorized reads before writes. A grouped integration task can span multiple steps in that order.
