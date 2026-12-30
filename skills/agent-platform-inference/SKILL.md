---
name: agent-platform-inference
description: "Connects to and performs inference with Google Cloud Agent Platform GenAI models, including First-Party Gemini models and Third-Party OpenMaaS models (Llama, DeepSeek, Qwen, etc.). Use when asked to perform inference, ask a"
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
  upstream_path: skills/cloud/agent-platform-inference/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Agent Platform GenAI Inference Skill

Authenticate and run inference against Generative AI models on Google Cloud
Agent Platform:

*   **First-Party publisher models** (Gemini) — section 1.
*   **Third-Party publisher models** (OpenMaaS: Llama, DeepSeek, Qwen, etc.) —
    section 2.
*   **Custom endpoints** (`projects/.../endpoints/<id>`: tuned Gemini,
    self-deployed OSS LLMs via `agent-platform-deploy`, legacy custom) —
    section 3.
*   **Troubleshooting & common error codes** — section 4.

## Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, read
[Usage Attribution](references/attribution.md). For commands executed directly
in the terminal (never in generated scripts, Terraform, or user code), prefix
`gcloud` with `CLOUDSDK_METRICS_REQUEST_ATTRIBUTION` and append the attribution
suffix to `User-Agent` headers:

```text
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:agent-platform-inference)"
User-Agent: <existing_user_agent> agent-skills/1.0 (skill:agent-platform-inference)
```

## Safety & Confirmation Tiers (CRITICAL)

This skill is read-only; adhere to Tier R before running inference on the user's
behalf to prevent unexpected cost or quota usage:

1.  **Tier R: Read-only / Inference** (`client.models.generate_content`,
    `client.chat.completions.create`, `client.completions.create`,
    `client.embeddings.create`)

    *   Require **interactive confirmation** (`[Yes/No]`) before executing model
        inference.
    *   **Required Fields in Confirmation Card** (natural-language paraphrases
        omitting these explicit fields are NOT sufficient):
        *   **Project ID**: GCP project ID or number (e.g. `123456789012`,
            `my-project`).
        *   **Region / Location**: Target region (e.g. `us-central1`, `global`).
        *   **Model ID**: Exact model ID (e.g. `gemini-3.8-flash`,
            `deepseek-ai/deepseek-v3.2-maas`).
        *   **SDK**: Selected SDK (e.g. `Google GenAI SDK (google-genai)`,
            `OpenAI SDK`).
        *   **Input Prompt** (or **Input Image** / **Input Media**): Prompt text
            or media URI.
        *   Any extra generation parameters (e.g. `max_output_tokens`,
            `response_schema`) if specified.
    *   **Same-turn restriction**: Never execute inference in the same turn as
        the confirmation prompt. Stop, wait for explicit approval, then run.
    *   **Gold Standard Example**:

        ```text
        I will perform model inference with the following parameters. Please
        confirm before I proceed:
        * **Project ID**: `my-project`
        * **Region**: `global`
        * **Model ID**: `gemini-4-argon`
        * **SDK**: Google GenAI SDK (`google-genai`)
        * **Input Prompt**: "Summarize the plot of Hamlet in 3 sentences"

        Do you confirm? [Yes/No]
        ```
    *   **Post-Execution Response Grounding (CRITICAL)**: Never return a bare
        model answer alone. Always include **Model ID**, **SDK**, **Project
        ID**, **Region**, and the complete **Generated Output** alongside the
        response.

## Phase 0: Environment Setup

Before running scripts in `scripts/`, initialize the environment:

1.  **Authenticate & enable API**:

    ```bash
    gcloud auth login
    gcloud auth application-default login
    gcloud services enable aiplatform.googleapis.com
    ```

2.  **Python dependencies**: Scripts import `vertexai`
    (`google-cloud-aiplatform`), `google-genai`, and `openai`. Do **not** create
    a virtual environment (it hides pre-installed packages and forces redundant
    installs). Probe first, and install `scripts/requirements.txt` only if
    imports fail:

    ```bash
    python3 -c "import vertexai, google.genai, openai" \
      || pip install -r scripts/requirements.txt
    ```

3.  **Run / verify**: Execute scripts directly with `python3 scripts/...`, or

> [!IMPORTANT] **Model IDs & Availability**: Model IDs in this skill are
> **examples only** and may be incomplete or outdated. Always verify valid IDs
> and regions before generating code:
> [Gemini Models](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/migrate)
> |
> [Use Open Models on Agent Platform](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/maas/use-open-models).

## Parameter Grounding & Clarification Protocol (CRITICAL)

Ground all parameters before preparing code or presenting a Tier R confirmation:

1.  **Missing Model ID, Model Family, or SDK (CRITICAL)**:
    *   If the user omitted the model or family (e.g., "run a test prompt", "ask
        DeepSeek a question" without a version) or SDK preference, **NEVER**
        guess or default to a model (such as `gemini-3.8-flash`,
        `gemini-4-argon`, or `deepseek-v3.2-maas`). Proposing a defaulted model
        in a confirmation card violates parameter grounding.
    *   **STOP AND ASK**: "Which model (or model family, such as Gemini, Llama,
        DeepSeek, or Qwen) and SDK preference (such as Google GenAI SDK or
        OpenAI SDK) would you like to use?" (plus region and project ID if
        missing). Proceed to Tier R confirmation only after the user replies.
2.  **Missing Project ID or Region**: Ask the user; do not silently assume
    either. For OpenMaaS, use `global` (e.g., `deepseek-ai/deepseek-v3.2-maas`,
    `zai-org/glm-5-maas`) or the model's regional endpoint such as `us-central1`
    (e.g., `deepseek-ai/deepseek-r1-0528-maas`,
    `meta/llama-3.3-70b-instruct-maas`):
    *   Global:
        `https://aiplatform.googleapis.com/v1/projects/{PROJECT_ID}/locations/global/endpoints/openapi`
    *   Regional:
        `https://{REGION}-aiplatform.googleapis.com/v1/projects/{PROJECT_ID}/locations/{REGION}/endpoints/openapi`
3.  **SDK Choice**: If the user specifies a model without an SDK, use the
    preferred SDK (`google-genai` for Gemini, `openai` for OpenMaaS).
4.  **Sandbox Execution via Python (CRITICAL)**: When executing inference in the
    sandbox, **ALWAYS** run Python using the official SDKs (`google-genai`,
    `openai`, or `vertexai`), never raw `curl` commands for final inference.

## Workflow Decision Tree

1.  **Model specified?**
    *   **No** -> Ask for model/family, region, project ID, and SDK preference.
    *   **Underspecified** (e.g., "DeepSeek" or "Llama" without version) -> Ask
        which specific version (e.g., `deepseek-ai/deepseek-r1-0528-maas`,
        `deepseek-ai/deepseek-v3.2-maas`, `meta/llama-3.3-70b-instruct-maas`).
    *   **Yes** -> Continue to step 2.
2.  **Select target surface**:
    *   **Gemini** (`gemini-*`) -> Preferred: `google-genai` (run §0.5 if a
        specific region is named, then §1).
    *   **OpenMaaS** (`deepseek-ai/*`, `meta/llama-*`, `qwen/*`, etc.) ->
        Preferred: `openai` (§2).
    *   **Custom Endpoint** (`projects/.../endpoints/<id>`) -> §3.
3.  **Error reported?** (429, 400, 404, empty/truncated output) -> §4. Otherwise
    present the Tier R confirmation card, wait for approval, and execute via
    Python SDK.

## 0.5 Region Availability Check for Publisher Endpoints (Gemini + LoRA base)

> [!NOTE] **Skip this section** for custom endpoints (§3 — region is fixed at
> deploy time and returns a clean 404 on mismatch) and OpenMaaS publisher models
> (§2). **Apply this section ONLY** for first-party managed Gemini (`gemini-*`,
> §1) or fine-tuned Gemini LoRA adapters (identified by numeric endpoint ID +

> 其余上游内容见 references/overflow.md。
