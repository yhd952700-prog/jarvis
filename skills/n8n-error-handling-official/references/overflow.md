# Overflow (moved from SKILL.md, 8000-char budget)

| Cause | Status | Error code | Path |
|---|---|---|---|
| Required field missing or wrong type | 400 | `validation_error` | Validate up front with the Set-based schema validator (see `references/examples/validation-subworkflow.ts` for the bare pattern and `validation-subworkflow-usage.ts` for the endpoint template), or, for trivial cases, an inline IF/Switch + dedicated 400 Respond. Don't go through error outputs. Ideally echo the schema in the response so the caller can self-correct. |
| Auth missing or invalid | 401 | `unauthorized` | Same. Check up front, return 401 directly. |
| Authenticated but not allowed | 403 | `forbidden` | Same. |
| Resource ID exists in request, doesn't in your data | 404 | `not_found` | Branch off the lookup result, not the lookup error. |
| Operation conflicts with current state (duplicate, race) | 409 | `conflict` | Detect with logic, not error output. |
| Caller exceeded rate limit | 429 | `rate_limit_exceeded` | Set `Retry-After` header. |
| Node threw and you don't know why | 500 | `internal_error` | The error-output path. |
| Third-party API errored | 502 | `upstream_error` | Error output of the HTTP Request node. |
| Workflow can't currently process (downstream down, rate-limited upstream) | 503 | `service_unavailable` | Detect via specific error, return with hint. |
| Third-party API timed out | 504 | `upstream_timeout` | Error output filtered by error message. |

**Two distinct flows:**

- **Validation failures (4xx)** are checked *upstream* of the work, via IF/Switch branches, not error outputs. Use a dedicated Respond per shape (400 missing field, 401 no auth, etc.).
- **Execution failures (5xx)** come out of error outputs ("we tried, something broke"). A single error responder for all 5xx is fine. Differentiate the body's `error` code by inspecting the failed node where useful.

**One Respond, expression-driven status code.** When the error path differs only by status code and message text (same body shape, no header/content-type changes), don't fan out to N Respond nodes via a Switch. The Respond to Webhook node accepts expressions in its `Response Code` and body fields. Compute the code inline, so one Respond node carries the whole error path.

```ts
// Response Code on a single Respond to Webhook node:
{{ (() => {
    const msg = $json.error?.message || $json.message || ''
    if (msg.includes('INVALID_ID')) return 400
    if (/429|too many/i.test(msg)) return 429
    if (/openrouter|anthropic|llm/i.test(msg)) return 502
    return 500
})() }}
```

Switch + N Responds only earn their place when responses diverge *structurally*: different headers, different body shapes, redirects, different content types. Same shape with a different number is one expression-driven Respond.

For full conventions including correlation IDs, retryable-vs-fatal flags, validation details, and rate-limit shapes, see `references/RESPONSE_SHAPES.md`.

## Workflow-level error workflows

For unattended workflows, configure the instance's error workflow (or per-workflow override) to point at a workflow that:

1. Captures the failure (workflow name, execution ID, error, stack).
2. Notifies someone (Slack, email, on-call).
3. Optionally enqueues a retry (with backoff).

Catches what per-node handling misses: timeouts, crashes between nodes, errors in unwired nodes.

See `references/ERROR_WORKFLOWS.md`.

## Reference files

| File | Read when |
|---|---|
| `references/API_WORKFLOWS.md` | Building or reviewing a webhook-trigger / respond-to-webhook workflow |
| `references/ERROR_WORKFLOWS.md` | Setting up workflow-level error catching for production workflows |
| `references/RESPONSE_SHAPES.md` | Defining the response body conventions for your APIs |
| `references/NODE_ERROR_OUTPUTS.md` | Wiring a per-node error output on individual fallible nodes |

## Anti-patterns

| Anti-pattern | What goes wrong | Fix |
|---|---|---|
| Webhook → process → respond, no error branch | Caller gets timeout or empty 500 | Wire every fallible node's `output(1)` to a Respond to Webhook |
| Single Respond to Webhook for both paths | Body shape doesn't tell caller what happened | Two Respond nodes, one per path, with explicit codes and bodies |
| Error path returns 200 with `{ "error": ... }` body | Caller's HTTP client treats it as success, so error handling never fires | Always 4xx/5xx for error paths |
| Catching errors in Code node and returning them as data | Downstream sees error-shaped data, workflow continues | Let it throw, configure `onError: 'continueErrorOutput'` and wire the error path |
| Production workflow with no workflow-level error workflow | A genuine failure goes nowhere | Set up an error workflow. See `ERROR_WORKFLOWS.md` |
| Generic "Internal Server Error" on every failure | Can't distinguish caller bug from upstream from rate limit | Structured error codes. See `RESPONSE_SHAPES.md` |
| Production node calls a flaky or rate-limited API with no `retryOnFail` | Every transient 429 or upstream blip surfaces as a 5xx, and alerts fire on noise | Set `retryOnFail: true, maxTries: 3, waitBetweenTries: 5000` on the node. See "Self-healing on transient failures" |
| 500 for everything not a 200 | Caller can't separate their bad input from your outage, so their monitoring fires on your noise | Map cause → status code. Caller issues are 4xx. |
| Switch over the error message → N Respond nodes that differ only by status code | 5 nodes for what's one Respond with an expression-driven `Response Code` | Compute the code inline in a single Respond. See "One Respond, expression-driven status code" above. |

