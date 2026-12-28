# Support MCP in both directions without requiring it for every operation

Workhub consumes tools through MCP where suitable, but an integration can use a native API, SDK, CLI, or event channel when required capabilities are missing. Workhub also exposes selected operations to external agents through its own MCP server. A client may request approval but cannot grant it on the user's behalf or retrieve secret values.

Keep the extension interfaces internal initially. Supporting another integration, agent, or model must not require loading arbitrary third-party code or bypassing the service's permission checks.
