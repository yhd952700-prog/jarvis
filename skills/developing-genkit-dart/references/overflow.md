**Installation:**
```bash
curl -sL cli.genkit.dev | bash # Native CLI
# OR
npm install -g genkit-cli # Via npm
# OR run commands directly with npx without a global install (prefix every genkit command):
# npx genkit-cli start -- dart run main.dart
```

**Primary pattern (default):** prefix `genkit start --` to your normal run
command. This collects telemetry from any Genkit code your program runs, whether
triggered from the dev UI, your own web server/web UI, or a plain script. Starts
the Developer UI (usually http://localhost:4000) for running flows, model and
agent playground, and browsing traces:

```bash
genkit start -- dart run main.dart
genkit start --noui -- dart run main.dart   # same, without the Dev UI (still a persistent server)
genkit start:flutter -- -d chrome           # Flutter apps: wires up the --dart-define flags for traces
```
`genkit start` runs until you stop it with Ctrl+C. That is expected and correct
for the common cases: a server your web/mobile app calls, or an interactive CLI
you exit yourself. `--noui` only drops the Dev UI; it is **not** a one-shot
command and will not exit on its own. Do **not** use `genkit start` as a
blocking step in automated/non-interactive contexts; use `flow:run` (below) for
that.

**Non-interactive use (agents/CI):** add the global `--non-interactive` flag
before `--` so the CLI uses defaults and never blocks on a prompt (e.g. the
first-run analytics notice):
`genkit start --non-interactive -- dart run main.dart` (works with `flow:run`
too).

**Run a flow (`flow:run`):** invoke a specific flow by name from the CLI. Append
your run command after `--` to spin up the runtime just for this run (the
command runs as-is to register your flows):
```bash
genkit flow:run myFlow '{"data": "input"}' -- dart run main.dart
```
This is **self-terminating**: it runs the flow once, prints a `Trace ID`, then
exits, so it's the right choice for a quick, non-interactive check (unlike
`genkit start`). Note: `flow:run` runs **flows** (`ai.defineFlow`), not agents;
you can't `flow:run` an agent (`ai.defineAgent`) directly. To exercise an agent
from the CLI, wrap one turn in a throwaway flow and run that (see
[Agents](references/agents.md)). Traces for this run can be inspected using the
trace commands below.

**Gotcha: top-level `final` declarations are lazy.** Flows and agents defined as
top-level `final` register with Genkit only when the symbol is first evaluated.
An empty `main()` registers nothing, so `flow:run` fails with
`Process exited before runtime was ready`. Reference the flow/agent symbols from
`main()` (or import a module that does) so their `define*` calls actually run.

**Debugging with traces:** the fastest way to see prompts, model inputs/outputs,
tool calls, latencies, and errors. Inspect from the terminal after any run under
`genkit start`:
```bash
genkit trace:list                        # find recent trace IDs
genkit trace:get <traceId>               # full trace details (inputs, outputs, tool calls, errors)
genkit trace:get <traceId> --format json # machine-readable JSON, safe to pipe into jq or other parsers
```

For machine-readable output, pass `--format json` to get clean JSON you can pipe
into `jq` or other parsers. The **default** output is human-oriented (banner/log
lines, possible truncation on large traces), so don't pipe that form directly;
use `--format json`, grep, or the Dev UI trace viewer.

**Documentation:**
```bash
genkit docs:search "streaming" dart
genkit docs:list dart
genkit docs:read dart/flows.md
```

## Plugin Ecosystem
Genkit relies on a large suite of plugins to perform generative AI actions,
interface with external LLMs, or host web servers.

When asked to use any given plugin, always verify usage by referring to its
corresponding reference below. You should load the reference when you need to
know the specific initialization arguments, tools, models, and usage patterns
for the plugin:

| Plugin Name | Reference Link | Description |
| ---- | ---- | ---- |
| `genkit_google_genai` | [references/genkit_google_genai.md](references/genkit_google_genai.md) | Load for Google Gemini plugin interface usage. |
| `genkit_vertexai` | [references/genkit_vertexai.md](references/genkit_vertexai.md) | Load for Gemini via Vertex AI (Google Cloud auth, versioned model IDs, embeddings incl. multimodal). |
| `genkit_anthropic` | [references/genkit_anthropic.md](references/genkit_anthropic.md) | Load for Anthropic plugin interface for Claude models. |
| `genkit_openai` | [references/genkit_openai.md](references/genkit_openai.md) | Load for OpenAI plugin interface for GPT models, Groq, and custom compatible endpoints. |
| `genkit_middleware` | [references/genkit_middleware.md](references/genkit_middleware.md) | Load for Tooling for specific agentic behavior: `filesystem`, `skills`, and `toolApproval` interrupts. |
| `genkit_mcp` | [references/genkit_mcp.md](references/genkit_mcp.md) | Load for Model Context Protocol integration (Server, Host, and Client capabilities). |
| `genkit_chrome` | [references/genkit_chrome.md](references/genkit_chrome.md) | Load for Running Gemini Nano locally inside the Chrome browser using the Prompt API. |
| `genkit_shelf` | [references/genkit_shelf.md](references/genkit_shelf.md) | Load for serving flows/models/agents over HTTP: `GenkitRouter` (core `package:genkit/io.dart`, standalone `dart:io`) and mounting it into Shelf apps. |
| `genkit_firebase_ai` | [references/genkit_firebase_ai.md](references/genkit_firebase_ai.md) | Load for calling Gemini directly from Flutter apps via Firebase AI Logic (App Check, Remote Config model names, grounding, image/TTS, Live API, `genkit start:flutter`). |
| `genkit_a2ui` | [references/a2ui.md](references/a2ui.md) | Load for A2UI (Agent-to-UI): streaming generative UI surfaces via the `a2ui()` middleware, rendered on Flutter with `a2ui_flutter`. |

## External Dependencies
Whenever you define schemas mapping inside of Tools, Flows, and Prompts, you
must use the [schemantic](https://pub.dev/packages/schemantic) library.
To learn how to use schemantic, ensure you read
[references/schemantic.md](references/schemantic.md) for how to implement type
safe generated Dart code. This is particularly relevant when you encounter
symbols like `@Schema()`, `SchemanticType`, or classes with the `$` prefix.
Genkit Dart uses schemantic for all of its data models so it's a CRITICAL skill
to understand for using Genkit Dart.

## Best Practices

- **Agent or flow?** If the task is conversational, multi-turn, or described as
  "an agent", "assistant", or "chatbot", build it with `ai.defineAgent` (see
  [Agents](references/agents.md)) rather than hand-rolling a `generate` + tools
  loop inside a flow. Reach for a plain flow only for single-shot, stateless
  generation.
- Always check that code cleanly compiles using `dart analyze` before generating
  the final response.
- Always use the Genkit CLI for local development and debugging.
- Verify with traces, not a blind run. Running the app directly (`dart run`)
  does not capture dev traces. See the [Genkit CLI](#genkit-cli-recommended)
  section for how to run your app and capture traces.
