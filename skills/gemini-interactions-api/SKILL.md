---
name: gemini-interactions-api
description: "Use the stateful, server-managed **Gemini Interactions API** on Gemini platform for multi-turn agent loops, cross-model handoffs, Long Decode continuation, background research, streaming, structured o"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/gemini-interactions-api/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Gemini Interactions API Skill

Use the stateful, server-managed **Gemini Interactions API** on Gemini platform
for multi-turn agent loops, cross-model handoffs, Long Decode continuation,
background research, streaming, structured output, and function calling.

> [!IMPORTANT]
> **CRITICAL: Unified SDK, Gemini 4 Models & Turn-Scoped Parameters**
>
> - **Unified SDK ONLY**: Use **`google-genai>=3.5.0,<4`** (`pip install
>   "google-genai>=3.5.0,<4"`; minimum `>= 2.34.0` for automatic Long Decode;
>   `>= 3.3.0` for Gemini 4 and `xhigh` types) or **`@google/genai@^3.3.0`**
>   (`>= 3.3.0, < 4`; minimum `>= 2.32.0` for automatic Long Decode; `>= 3.3.0`
>   for Gemini 4 and `xhigh` types). Legacy SDKs (`google-cloud-aiplatform`,
>   `@google-cloud/vertexai`, `google-generativeai`, `@google/generative-ai`)
>   are **strictly unsupported** for Interactions. *Mandatory Instruction*: When
>   explaining client initialization or writing import code, explicitly warn
>   that legacy packages like `google-cloud-aiplatform` and
>   `google-generativeai` are strictly unsupported for interactions.
> - **Supported Models (Gemini 4 Default)**: Default to
>   **`gemini-4-hydrogen`** (fast, balanced, `low`–`xhigh`),
>   **`gemini-4-neon`** (complex coding, reasoning, reviews, `low`–`xhigh`),
>   **`gemini-4-carbon`** (max multi-file/research depth, `low`–`high`;
>   `"xhigh"` returns `HTTP 400`), or **`gemini-3.5-flash-lite`**
>   (lightweight). Interactions relies on `previous_interaction_id` and implicit
>   prefix caching; for explicit `cached_content`, use `generate_content` with
>   `gemini-3.8-flash` (see `gemini-api`). Refer to
>   [latest model versions](https://docs.cloud.google.com/gemini/platform/models/migrate.md).
>   Legacy models (`gemini-2.5-*`, `gemini-2.0-*`, `gemini-1.5-*`,
>   `gemini-3-flash-preview`) are deprecated and unsupported for Interactions.
>   *Mandatory Instruction*: In any interaction response, warn that legacy
>   models like `gemini-2.5-*`, `gemini-2.0-*`, or `gemini-1.5-*` are
>   deprecated and unsupported; substitute `gemini-4-hydrogen` if asked for a
>   deprecated model.
> - **Model & Agent Targeting**: Target foundation models via
>   `model="gemini-4-hydrogen"` (or `gemini-4-neon`/`gemini-4-carbon`), or
>   managed/custom agents (`antigravity-preview-09-2026`,
>   `deep-research-preview-04-2026`, or custom agents from
>   `client.agents.create()`) via `agent="<AGENT_ID>"`. Managed agents
>   (`antigravity-preview-09-2026` and custom agents) require
>   `environment="remote"`.
> - **Turn-Scoped Parameters & Lowercase `thinking_level`**:
>   `system_instruction`, `tools`, and `generation_config` are **strictly
>   per-request** (never inherited across `previous_interaction_id`). Pass
>   identical `system_instruction` and `tools` on every turn to preserve 95%
>   implicit caching. Pass **lowercase** `thinking_level` (`"low"`, `"medium"`,
>   `"high"`, `"xhigh"`) in `generation_config`; uppercase returns `HTTP 400`.
> - **Shared State vs. Per-Model KV Caches**: `previous_interaction_id` shares
>   conversation state across Carbon, Neon, and Hydrogen, **NOT KV caches** (KV
>   caches are strictly per-model) and **NOT hidden thought traces**. Batch
>   turns per model (or scope Executor subagents) and write key decisions into
>   visible text before switching models.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## 1. Authentication & Client Initialization

Prerequisites:
[install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md),
verify an active Cloud Billing account
([Pricing](https://cloud.google.com/pricing)) and `roles/aiplatform.user`,
authenticate with `gcloud auth login` and Application Default Credentials
(ADC) (`gcloud auth application-default login`), then select your project
(`gcloud config set project {project_id}`) and enable the API
(`gcloud services enable aiplatform.googleapis.com`). Set environment variables
(recommended), using `global` (default) or multi-region `us`/`eu` for data
residency and Customer-managed encryption keys (CMEK) — see
[supported locations](https://docs.cloud.google.com/gemini/platform/resources/locations.md)
(single-region locations like `us-central1` are not supported for Interactions
and return `HTTP 400`):

```bash
export GOOGLE_GENAI_USE_ENTERPRISE=true
export GOOGLE_CLOUD_PROJECT="your-project-id"
export GOOGLE_CLOUD_LOCATION="global"  # or "us" / "eu" for data residency & CMEK
```

```python
from google import genai

# Recommended: reads GOOGLE_GENAI_USE_ENTERPRISE, GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION
client = genai.Client()

# Explicit inline ADC: genai.Client(enterprise=True, project="your-project-id", location="global")
# API Key Auth:        genai.Client(enterprise=True, api_key="YOUR_API_KEY")  # omit project/location
```

## 2. Core Python Patterns

### Single-Turn & Multi-Turn Stateful (`previous_interaction_id`)

Interactions are stored on the server by default (`store=True`, retained for 7
days) and resolved across turns via `previous_interaction_id` (pass
`store=False` for Zero Data Retention (ZDR), which disables
`previous_interaction_id` and `background`). Read responses via
`interaction.output_text`:

```python
SYS = "Be concise."

# Turn 1 (single-turn or start of stateful chain)
turn1 = client.interactions.create(
    model="gemini-4-hydrogen",
    system_instruction=SYS,
    input="Hi! My name is John. I am working on AI agents.",
    store=True,
    generation_config={"thinking_level": "high"},  # lowercase required
)
print(turn1.output_text)

# Turn 2: server resolves prior state via previous_interaction_id
turn2 = client.interactions.create(
    model="gemini-4-hydrogen",
    system_instruction=SYS,  # turn-scoped: resend identical string for 95% cache hit
    input="What is my name?",
    previous_interaction_id=turn1.id,
    generation_config={"thinking_level": "high"},
)
print(turn2.output_text)
```

### Real-Time Streaming

```python
# Event sequence: interaction.created -> (step.start -> step.delta(s) -> step.stop)+ -> interaction.completed
for event in client.interactions.create(
    model="gemini-4-hydrogen",
    input="Write a short poem about debugging.",
    stream=True,
):
    if event.event_type == "step.delta" and event.delta.type == "text":
        print(event.delta.text, end="", flush=True)
    elif event.event_type == "interaction.completed":
        print()
```

### Structured Output (`response_format`)

> 其余上游内容见 references/overflow.md。
