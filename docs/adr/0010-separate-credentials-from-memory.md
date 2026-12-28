# Keep credentials separate from AI memory

The user wants one place to manage passwords, tokens, and other secrets without making them part of what an agent remembers. Workhub retains intentionally saved values in a separate Credential Vault, not in Memory, even when the user asks it to remember something. Workhub can change the vault's storage provider later without migrating knowledge or rewriting task history.

## Consequences

- Saving a credential and authorizing its use are separate decisions. Connecting a source does not authorize harvesting secrets from its content.
- Workhub stores only opaque references outside the vault when a connection requires one. Secret values do not belong in search indexes, model requests, handoffs, activity records, or general exports.
- Start with an operating-system secure store behind a replaceable interface, preferring macOS Keychain on the user's Mac. Require fresh user authentication to reveal or copy a value. Vault backup and recovery remain separate from ordinary workspace portability.
