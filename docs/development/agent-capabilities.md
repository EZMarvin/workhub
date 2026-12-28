# WH-01: Native agent capabilities

**December 23, 2026 · M1.** Codex start and observation were verified end to end for a private review. Missing secondary agents do not block that workflow. The fallbacks below are design guidance, not claims about implemented features.

## Evidence and scope

The initial inventory used local version and help output and public vendor documentation. The [live verification record](private-reviews.md) covers a subsequent native review. Browser reconnection is not native session resume. Stop and clarification behavior were tested with fixtures only.

| Surface | Local finding |
| --- | --- |
| Codex | **Live:** bundled `0.180.0-alpha.5` completed a structured, ephemeral read-only review. Standalone `0.142.0` reported signed in but its synthetic preflight returned 401. |
| Claude Code | **Verified help:** `claude --version` reported `2.1.329 (Claude Code)`. Checked `claude --help`. Print mode and background sessions are distinct. |
| Claude | **Unavailable through the checked CLIs:** the standalone chat product is not Claude Code. No separate chat adapter was established. Desktop, browser and account availability were not checked. |
| Grok Build | **Installed, not entitled (December 24, 2026):** unified CLI `2.0.25`, signed in through a team-managed cursor.com account. Headless `-p` runs return "Permission Denied: Grok Build isn't available for this account yet", so no synthetic review completed. Help lists `--output-format streaming-json`, `--sandbox read-only`, `--permission-mode` and `--session-id`. Team-managed inference rejects `--json-schema`; `--tools ""` still advertised built-in tools. A temporary `HOME` with `GROK_HOME` unchanged excluded personal skills, plugins, MCP servers and rules but kept team hooks. |

**Verified** means directly observed for the stated build and mode. **Untested** means runtime behavior is unknown. **Unavailable** means there was no usable entry point in scope. **Unsupported** applies only to a specific interface with an explicit limitation, not to the whole product. Silence in help is not proof of absence.

## Capability matrix

**H** = advertised in local help; **D** = vendor documentation only, possibly for a different version. Both mean **untested** operationally. **U** = untested without an established mechanism; **A** = unavailable here; **X** = unsupported as scoped. Each row's fallback applies to all four agents until the exact operation and mode are verified.

| Operation | Codex | Claude Code | Claude | Grok Build | Safe fallback |
| --- | --- | --- | --- | --- | --- |
| Start | Verified: `exec --sandbox read-only --ephemeral` | H: `-p` for print or `--bg` for background | A | A; D: `-p` | Prepare an authorized handoff for manual use. Mark it **not started**; never silently switch agents. |
| Observe | Verified: JSONL progress through structured draft and turn completion | H: print `--output-format stream-json`; `logs` shows recent background output | A | A; D: `--output-format streaming-json` | Show the last confirmed event and timestamp. Mark live state unknown and offer native inspection. |
| Interrupt | D: App Server `turn/interrupt`; U: targeted `exec` cancellation | H: `stop <id>` targets a background session, not a print turn | A | A | Ask the user to stop in the native tool. Keep cancellation unconfirmed until a terminal outcome is known. |
| Resume | H: `exec resume <UUID>` continues a saved conversation | H: `--resume <id>`; `--bg` can copy a running session | A | A; D: `--resume <id>` | Open the original session manually. If unavailable, retain the task and require an explicit decision before starting a separate run. |
| Discover external sessions | H: `resume` picker; D: App Server `thread/list` with source filters | H: `agents` for background sessions; `--resume` picker for conversations | A | A | List only known Workhub runs. Let the user link a specific authorized native ID or URL; do not scan histories or infer ownership. |
| Request input | D: App Server `item/tool/requestUserInput`; U: interactive round trip in `exec` | H: print accepts `--input-format stream-json` and host permission prompts; U: general question round trip | A | A; D: X for interactive prompts in `-p` | Record the question as waiting, let the user answer natively and confirm continuation. Never turn an answer into permission. |
| Report costs | D: `thread/tokenUsage/updated` reports tokens; U: monetary cost | D: JSON `total_cost_usd` is an API-equivalent estimate; H: `--max-budget-usd` is a limit, not usage | A | A; D: JSON `usage` reports tokens; U: monetary cost | Show **Unknown**, never zero, for missing measurements. Separate per-run tokens, estimates and billed amounts. |

## Private review boundary

- **Choose one control surface per run.** `exec` is a candidate for one-shot review. Local help labels App Server experimental and offers stdio. Evaluate it separately for interactive controls; do not assume it can take over an unrelated CLI process. Do not weaken sandbox, trust or approval checks. A read-only filesystem alone does not prevent posting: withhold write-capable integrations.
- **Reconnect without dispatching.** Persist the Workhub run ID, native identifiers and last event cursor. Replay recorded progress on browser reconnect. If the service loses the worker and cannot reconcile it, mark tracking interrupted, not cancellation confirmed. Never resume by recency or start a replacement automatically.
- **Require separate authorization for runtime verification.** Before enabling a control, record the exact version, mode, authorized scope and observed outcome. Verify cancellation against the intended turn, input against the pending question, and reconnection against the same run. A fixture is not a live review.

## Official references

- [OpenAI: Codex App Server](https://learn.chatgpt.com/docs/app-server) — thread visibility, turn lifecycle, requests and token notifications.
- [Anthropic: Run Claude Code programmatically](https://code.claude.com/docs/en/headless) — print-mode output and cost interpretation.
- [xAI: Grok Build headless mode and scripting](https://docs.x.ai/build/cli/headless-scripting) — non-interactive restrictions, output formats, usage and saved sessions.
