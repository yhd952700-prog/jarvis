# Overflow (continued from SKILL.md)

2. **RTC quickstart and runtime gate.** Use **[references/rtc/README.md](references/rtc/README.md)** to determine whether the Web video-call First Success workflow applies; its execution and evidence rules live in **[references/rtc/quickstarts.md](references/rtc/quickstarts.md)**. App startup and page availability do not prove a successful RTC call. Claims about bidirectional media require current user-provided evidence.

3. **ConvoAI quickstart source gate.** For new RTC-based ConvoAI apps, demos and first integrations without a proven working baseline ([scope](references/conversational-ai/quickstarts.md#scope)): start at **[references/conversational-ai/README.md](references/conversational-ai/README.md)** and use the official quickstart as the source of truth before generating or adapting code. Runtime proof validates the user's environment and project, not whether Agora's official quickstart works.

4. **CLI readiness gate.** Before any mutating Agora CLI command (`init`, `quickstart`, `project`, or `login`), run the read-only probe in **[references/cli/README.md](references/cli/README.md)**. Before login, check `agora login --help`. Follow the [login flow](references/cli/install-auth.md#login-flow) and add `--source skill` only if listed. Block normal CLI workflow when `agora version` is below Minimum CLI `0.2.1`, when PATH still resolves an older binary, or when config schema is newer than the running CLI. Installers are allowed only as readiness remediation after user approval. Use the documented curl-first upgrade path. Do not use installer force flags to bypass a refusal.

When a ConvoAI quickstart already has `AGORA_APP_ID` and
`AGORA_APP_CERTIFICATE` in the environment, those values go through the
template-aware `agora quickstart env write` path after CLI readiness. If the CLI
is missing and cannot be installed within the approved scope, clone the official
quickstart directly and map the values manually instead of stopping. Never use
an opaque shell pipeline; write the env file and verify it as separate actions.

### ConvoAI Enforcement

Apply these rules to new RTC-based ConvoAI apps, demos and first integrations without a working baseline until the official quickstart has been cloned and inspected:

- **Source-scope stop:** before touching the user's app, the agent must clone or open the official quickstart, identify the relevant source files, and create a copy map. Do not generate code from memory or scaffold a replacement app.
- **Runtime proof fields:** track `quickstart_repo_cloned`, `official_start_command_run`, `agent_join_verified`, and `rtc_client_connected`. These prove the user's environment and Agora project are working before declaring success; definitions and user-visible output rules live in **[references/conversational-ai/quickstarts.md](references/conversational-ai/quickstarts.md)**.
- **Command policy:** use the documented official quickstart commands verbatim for first success. Do not substitute alternate scaffolding, equivalent startup commands, a custom server, or a replacement architecture before all baseline gate fields are true.
- **Silent-by-default response contract:** internally reconcile the baseline gate before every actionable reply. Show the user a footer only on the first ConvoAI reply, when a gate flips, when an action is blocked, or when the user asks for status. Routine commands and Q&A should not include a footer.
- **Allowed quickstart customization:** when starting from scratch in the cloned quickstart, update the agent's user-facing prompt, greeting, persona, scenario details, or other documented configuration fields to match the user's requested agent. Keep the sample's architecture, lifecycle, token flow, env names, and documented commands intact.
- **Recovery rule:** if the agent has generated a session start or join payload from memory, created SDK implementation files without first inspecting the quickstart source, created a new `package.json` / `routes/` / scaffold for a ConvoAI app, or changed documented command semantics, stop the custom path. Acknowledge the deviation in plain language, show the current quickstart/source status, propose the exact next official sample step, and do not continue custom edits until source alignment is restored.
- **Do-not-re-ask rule:** resolve required values in this order: session memory, workspace detection, then one focused user question. Explicit user statements always win over detected values, and the latest user statement wins on conflict. Do not ask again for a value the user already provided unless they explicitly change it.

## Documentation Lookup

Local references are Level 1 and must be checked first.

Go to [references/doc-fetching.md](references/doc-fetching.md) only when:

- the local module does not cover the needed detail
- the user asks for the latest matrix or latest schema
- the question depends on API version selection, exact current request/response fields, error codes, or release notes

For ConvoAI provider or vendor questions, start with **[references/conversational-ai/README.md](references/conversational-ai/README.md)** and let that module decide whether live docs are required.

**If MCP is unavailable or Level 2 fetch fails**: use the fallback URLs in `doc-fetching.md` to reach the official markdown docs directly. Never fabricate API parameters — always tell the user to verify against official docs if live fetch is unavailable.

If the user explicitly asks about the Agora Docs MCP server (`agora-docs-mcp`),
see [references/mcp-tools.md](references/mcp-tools.md). It is for traversing
Agora docs, not for using Agora backends.
