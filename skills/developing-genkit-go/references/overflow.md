**Run a flow (`flow:run`):** invoke a specific flow by name from the CLI. Append
your run command after `--` to spin up the runtime just for this run (the
command runs as-is to register your flows):
```bash
genkit flow:run myFlow '{"data": "input"}' -- go run .
genkit flow:run myFlow '{"data": "input"}' --stream -- go run .   # with streaming
genkit flow:run myFlow '{"data": "input"}' --wait -- go run .     # wait for completion
```
This is **self-terminating**: it runs the flow once, prints a `Trace ID`, then
exits, so it's the right choice for a quick, non-interactive check (unlike
`genkit start`). Traces for this run can be inspected using the trace commands
below.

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
genkit docs:search "streaming" go
genkit docs:list go
genkit docs:read go/flows.md
```

See [references/getting-started.md](references/getting-started.md) for full CLI
and Developer UI details.

## Key Guidance

- **Pass `g` explicitly.** The `*Genkit` instance returned by `genkit.Init` is
  the central registry. Pass it to all Genkit functions rather than storing it
  as a global. This is a core pattern throughout the SDK.
- **Wrap AI logic in flows.** Flows give you tracing, observability, HTTP
  deployment via `genkit.Handler`, and the ability to test from the Developer UI
  and CLI. Any generation call worth keeping should live in a flow.
- **Verify with traces, not a blind run.** Running the app directly (`go run .`)
  does not capture dev traces. See the [Genkit CLI](#genkit-cli-recommended)
  section for how to run your app and capture traces.
- **Use `jsonschema:"description=..."` struct tags on output types.** The model
  uses these descriptions to understand what each field should contain. Without
  them, structured output quality drops significantly.
- **Write good tool descriptions.** The model decides which tools to call based
  on their description string. Vague descriptions lead to missed or incorrect
  tool calls.
- **Use `.prompt` files for complex prompts.** They separate prompt content from
  Go code, support Handlebars templating, and can be iterated on without
  recompilation. Code-defined prompts are better for simple, single-line cases.
- **Use `DefineResumableTool` for interrupts.** Claim paused calls with the
  tool's `Interrupted` method and resume with `ai.WithResume`.
  `ai.InterruptWith`, `RestartWith`/`RespondWith`, and `WithToolRestarts` are
  deprecated; `genkitx.DefineInterruptibleTool` and `ai/exp/tool` were removed
  in v1.14.0. See [references/tools.md](references/tools.md).
- **Reach for built-in middleware before writing one.** `Retry`, `Fallback`,
  `ToolApproval`, `Filesystem`, `Skills`, and `SoftToolErrors` cover the common
  cross-cutting needs and compose with each other via `ai.WithUse`. See
  [references/middleware.md](references/middleware.md). When you do write custom
  middleware, allocate per-call state in closures captured by `New`, and guard
  anything that `WrapTool` mutates because tools may run concurrently.
- **Look up the latest model IDs.** Model names change frequently. Check
  provider documentation for current model IDs rather than relying on hardcoded
  names. See [references/providers.md](references/providers.md).
