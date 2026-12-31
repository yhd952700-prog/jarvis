Pass a `TextResponseFormat` dict (`{"type": "text", "mime_type":
"application/json", "schema": Book.model_json_schema()}`) or
`TextResponseFormat(mime_type="application/json", schema=...)` from
`google.genai.interactions` to `response_format` (or pass
`response_format=Book.model_json_schema()` with
`response_mime_type="application/json"`, though top-level
`response_mime_type` is deprecated). Do **not** pass a raw Pydantic class
(`Book`) directly (`ValidationError`) or omit `mime_type="application/json"`
on a `TextResponseFormat` dict (`HTTP 400`). When answering structured-output
questions, explicitly explain that `interaction.output_text` returns valid JSON
matching the schema:

```python
from pydantic import BaseModel, Field

class Book(BaseModel):
    title: str = Field(description="The title of the book")
    author: str = Field(description="The book's author")
    year_published: int

interaction = client.interactions.create(
    model="gemini-4-hydrogen",
    input="Recommend one famous sci-fi book.",
    response_format={
        "type": "text",
        "mime_type": "application/json",
        "schema": Book.model_json_schema(),
    },
)
# interaction.output_text returns valid JSON matching the Book schema
print(interaction.output_text)
book = Book.model_validate_json(interaction.output_text)
```

### Function Calling (Agent Tool Use)

Declare tools as flat `{"type": "function", ...}` dicts (or
`google.genai.interactions.Function(...)`); raw Python callables are not
accepted by `interactions.create`. Tool requests appear as flat
`"function_call"` steps (`step.id`, `step.name`, `step.arguments`). Return
results as `"function_result"` steps referencing `call_id=step.id` and resend
`tools` (turn-scoped):

```python
stock_tool = {
    "type": "function",
    "name": "get_stock_price",
    "description": "Gets the stock price for a given ticker symbol.",
    "parameters": {
        "type": "object",
        "properties": {
            "ticker": {"type": "string", "description": "The stock ticker symbol"},
        },
        "required": ["ticker"],
    },
}

def get_stock_price(ticker: str) -> float:
    return 175.50 if ticker.upper() == "GOOG" else 100.0

turn1 = client.interactions.create(
    model="gemini-4-hydrogen",
    input="What is the stock price of GOOG?",
    tools=[stock_tool],
)
tool_results = []
for step in turn1.steps or []:
    if step.type == "function_call" and step.name == "get_stock_price":
        price = get_stock_price(step.arguments.get("ticker"))
        tool_results.append({
            "type": "function_result",
            "name": step.name,
            "call_id": step.id,
            "result": {"price": price},
        })
if tool_results:
    final_turn = client.interactions.create(
        model="gemini-4-hydrogen",
        input=tool_results,
        tools=[stock_tool],  # turn-scoped: resend identical tools on every turn
        previous_interaction_id=turn1.id,
    )
    print(final_turn.output_text)
```

### Managed Agents & Background Execution (`background=True`)

Target autonomous managed agents (`antigravity-preview-09-2026` with
`environment="remote"`, `deep-research-preview-04-2026`, or custom agents from
`client.agents.create()`):

```python
import time

job = client.interactions.create(
    input="Analyze competitive positioning for solar energy providers.",
    agent="deep-research-preview-04-2026",
    background=True,
)
while True:
    job = client.interactions.get(job.id)
    if job.status == "completed":
        print(job.output_text)
        break
    elif job.status in ("failed", "cancelled"):
        print(f"Ended with status: {job.status}")
        break
    time.sleep(10)
```

## 3. REST Endpoint & Reference Routing

For HTTP/REST (`curl`), send `POST` to
`https://aiplatform.googleapis.com/v1beta1/projects/{PROJECT_ID}/locations/{LOCATION}/interactions`
(`locations/global`, or multi-region `locations/us` on
`aiplatform.us.rep.googleapis.com` and `locations/eu` on
`aiplatform.eu.rep.googleapis.com`; single-region endpoints are unsupported; or
`/v1beta1/locations/global/interactions` with `x-goog-api-key` for API Key
Auth) with `"model"` or `"agent"`, `"input"` steps (`"type": "user_input"`),
and optional `"previous_interaction_id"`, `"background": true`, or
`"stream": true` (Server-Sent Events via `Content-Type: text/event-stream` and
`Transfer-Encoding: chunked` printed continuously by `curl`).

Read **only** the matching line range below when needed:

| Topic | Reference & Line Range |
| :--- | :--- |
| Thinking levels (`L11-L32`), Multi-model Planner + Executor & 3-gate escalation (`L34-L92`), Per-model KV caching & chunk resets (`L94-L130`), Long Decode >64K-1M & `ContinuationInterruptedError` (`L132-L201`), Reverse-order `delete()` (`L203-L214`) | [references/orchestration_and_long_decode.md](references/orchestration_and_long_decode.md) |
| TypeScript/JS: Client init & stateful gotchas (`L16-L48`), Streaming & structured output (`L50-L80`), Function calling & agents (`L82-L130`) | [references/typescript.md](references/typescript.md) |
| REST (`curl`): Endpoint, auth & gotchas (`L15-L42`), SSE streaming (`L44-L74`), Background managed agent (`L76-L98`) | [references/rest_api.md](references/rest_api.md) |
| Data model: Step types (`L10-L32`), Content types (`L34-L38`), Accessors & continuation fields (`L40-L52`), Streaming events (`L54-L63`), Delta types (`L65-L76`), Retention & delete order (`L78-L88`) | [references/data_model.md](references/data_model.md) |
