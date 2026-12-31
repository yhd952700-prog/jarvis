`genkit start` wraps any Python program that uses Genkit, capturing traces from
every action while forwarding stdio cleanly. Running `uv run` directly skips
trace capture.

**Primary pattern (persistent server + Dev UI):**
```bash
genkit start -- uv run src/main.py
genkit start --noui -- uv run src/main.py   # persistent runtime without opening the Dev UI
```
`genkit start` runs until stopped with Ctrl+C (even with `--noui`). Do **not**
run `genkit start` as a blocking step in automated/non-interactive scripts; use
`flow:run` instead.

**Non-interactive use (agents/CI):** pass `--non-interactive` before `--` so the
CLI never blocks on prompts:
```bash
genkit start --non-interactive -- uv run src/main.py
```

**One-shot flow execution (`flow:run`):** spins up the runtime, invokes one
`@ai.flow()` by name, prints a `Trace ID`, and exits:
```bash
genkit flow:run myFlow '{"data": "input"}' -- uv run src/main.py
```
Note: `flow:run` invokes flows (`@ai.flow()`), not agents (`ai.define_agent`).
Wrap a single agent turn in a helper flow to exercise it via `flow:run` (see
[Agents](references/agents.md)).

**Inspecting traces:**
```bash
genkit trace:list                        # list recent trace IDs
genkit trace:get <traceId>               # human-readable trace inspection
genkit trace:get <traceId> --format json # machine-readable JSON for jq / scripts
```
Always pass `--format json` when piping into `jq` or other parsers.

See [Dev Workflow](references/dev-workflow.md) for the full pre-run checklist
and Dev UI walkthrough.

## References

- [Migrating from 0.12 to 0.13](references/migrating-from-0.12.md):
  Deterministic 0.12 -> 0.13 renames, config flattening, `PublicError`, and
  `exp` moves.
- [Examples](references/examples.md): Structured output, streaming, media parts,
  flows, tools, interrupts, cancellation, embeddings.
- [Setup](references/setup.md): Project bootstrap with `uv`, version alignment,
  and provider plugins.
- [Common Errors](references/common-errors.md): Fast fixes for 0.13 validation
  errors, HTTP 500 redaction, streaming, and sessions.
- [FastAPI](references/fastapi.md): `serve_flow`, `serve_agent`, `PublicError`,
  SSE streaming, and parallel flows.
- [Dotprompt](references/dotprompt.md): `.prompt` files, schema validation,
  variants, partials, and helpers.
- [Evals](references/evals.md): 0.13 evaluator syntax (deprecated; removed in
  1.0).
- [Dev Workflow](references/dev-workflow.md): `genkit start`, Dev UI, and trace
  verification checklist.
- [Agents (Experimental)](references/agents.md): Multi-turn stateful agents
  (`genkit.exp`).
