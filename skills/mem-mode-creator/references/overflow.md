If alerts were requested and both bot token and chat ID are already present, ask permission to reuse them and send a test. If credentials are missing, explain the BotFather steps from the Telegram reference.

Run the credential helper only after explicit consent:

```bash
node <skill-directory>/scripts/configure-telegram.mjs \
  --types <comma-separated-approved-types> \
  --concepts <comma-separated-approved-concepts>
```

The helper accepts the token through hidden terminal input, validates it with `getMe`, discovers or asks for the chat ID, sends a test message, and stores the settings with owner-only permissions. Never pass the token as an argument.

If the agent environment cannot give the user control of an interactive terminal, show the exact helper command and pause for the user to run it locally. This is the only acceptable manual boundary; do not ask them to paste the token into chat as a workaround. After they confirm, inspect only whether the credential fields are present—never print their values.

## 7. Restart and prove the result

Read the configured runtime before restarting. For a worker runtime, use the verified CLI restart path:

```bash
```

If the CLI shim is unavailable, run the installed plugin's `scripts/worker-service.cjs restart` with Bun. Do not use a bare restart HTTP request when the verified CLI path is available.

Verify all of the following:

1. Restart reports a new healthy worker and exits successfully.
2. The installed file exists under the resolved data directory.
3. `settings.json` names the intended `CLAUDE_MEM_MODE` without displaying secrets, or, for a project-only mode, the project's `.claude-mem.json` names it.
4. Request full startup context with the `session_start_context` MCP tool when available. Otherwise call `/api/context/inject?project=mode-creator-verification&full=true` on the configured local worker.
5. Startup context contains `Mode: <mode name> (<mode id>)`. For a project-only mode this line still names the global mode, so instead check that `GET /api/modes` on the worker lists the new mode id; the project records in it from its next prompt.
6. If Telegram was configured, the test message arrived.

If the worker falls back to `code`, inspect the worker log for a mode validation or lookup error, repair the mode, and repeat the restart. Do not describe a fallback as successful activation.

## 8. Hand off clearly

Conclude with:

- Active mode name and ID.
- Installed path.
- Observation types and concepts.
- Telegram trigger types/concepts, or “unchanged.”
- Restart and startup-context verification result.
- Backup paths for rollback.
- One short example of what the new mode will now remember.

Never include the Telegram bot token in the handoff.