# M1 private review runbook

## Safe demo

Run `make demo` and open <http://127.0.0.1:8748/#reviews>. The badge reads **Demo · Simulated**. Select **Try demo**, load the requests, and import the example. Check the simulation box and start. Refresh during the run, then inspect the finding at `summary.py:11`. Task details remain editable. The temporary database is discarded on shutdown. No signed-in tools are needed.

## Live acceptance — passed for one authorized review

The approved live check used one existing task and one text file. GitHub identity, revisions, source link and author matched. After two failed attempts, a separately authorized retry completed with the bundled Codex CLI. The browser reconnected while the run was active. Only one new run was queued. The saved draft contained one finding and its location matched the pinned file. The task stayed open and nothing was published.

The standalone CLI rejected a synthetic request even after login. The bundled CLI passed a structured synthetic check under the same isolation settings. See [setup](setup.md) to select it explicitly. Only start and observation were verified live. A correct source location does not establish the impact of a finding: check the PR description and deployment context separately.

## Running an authorized review

Only use a PR whose contents may be sent to the configured Codex service. Private means not posted to GitHub; it does not mean offline inference. The CLI uses its local authentication and ignores the user's Codex configuration file for isolation. If your organization requires a custom provider or specific configuration, do not start a review until the setup is approved. Model usage can incur costs.

1. Confirm `gh` for GitHub.com and `codex` are installed and signed in outside Workhub. Never paste a credential into a task or a clarification.
2. Open <http://127.0.0.1:8747/#reviews>. Click **Check account**, confirm the displayed username, then **Load requests**. Workhub lists up to 30 open review requests for that account. Reset clears the browser selection; it does not sign out of GitHub CLI.
3. Pick an authorized request. Compare its author, repository, number and revision with GitHub. **Create review task** saves only metadata locally. Inspect the diff, description and conversation in GitHub first. Do not proceed with secrets or restricted material. There is no automatic secret scanner.
4. Check the **Codex CLI** panel. It shows the selected build and other installed builds. **Test Codex** sends a small synthetic patch, never repository code, and costs one model call. Reviews stay blocked until the selected path and version pass. A different build needs its own test; restart with the copied launch command to switch.
5. Confirm permission to share the selected changes. **Start private review** fetches the file patches, the PR description and up to 30 recent visible conversation comments, then sends them to Codex. The timeline shows what discussion was included. Workhub supplies no publishing tool. Verify the run can be observed after refreshing without a second submission. Cancellation stops the local process; it cannot recall data already transmitted or guarantee a refund.
6. Inspect the private draft and source links. A clarification starts a fresh attempt with the question and answer after confirmation, not a native session resume. Check the findings against the pinned head. Completing the review does not complete the task.
7. Record only the approved test scope and outcome in the milestone record. Do not post a comment, modify the PR, or start M2.

## Limits and recovery

- GitHub.com only. At most 100 changed text files, 96,000 UTF-8 bytes of patch text and a 1 MiB file-list response. The description is cut at 8,000 characters and each comment at 2,000, with 12,000 characters for the newest comments; hidden comments and review threads are excluded. Truncation is shown in the timeline.
- A rejected Codex session during a review marks that build's test failed. Run **Test Codex** again after `codex login`. Missing, binary, inconsistent, and oversized changes stop before the model call. If the account or revision changes, reload the requests and select the current revision.
- One worker, ten minutes per attempt. An interrupted attempt is never automatically replayed. A successful draft is retained for that revision. The first version checks cited paths and line numbers against shown new-side hunk lines, not the semantic accuracy of the finding.
- `gh` and `codex` own their sign-in state. The separate vault adapter is tested using synthetic credentials, not a personal Keychain. No credential management UI, external publishing, or automatic reviews are enabled.
