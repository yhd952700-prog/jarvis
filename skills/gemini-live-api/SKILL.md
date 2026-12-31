---
name: gemini-live-api
description: "> [!IMPORTANT] > Gemini Enterprise Agent Platform was previously named \"Vertex AI\"; the API > service endpoint remains `aiplatform.googleapis.com`."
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
  upstream_path: skills/cloud/gemini-live-api/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> [!IMPORTANT]
> Gemini Enterprise Agent Platform was previously named "Vertex AI"; the API
> service endpoint remains `aiplatform.googleapis.com`.

# LiveAPI Service Skill

This skill provides instructions for generating a **LiveAPI client service
class** that connects to the Gemini Enterprise Agent Platform Live API over
WebSockets (`LlmBidiService/BidiGenerateContent`), as well as diagnosing and
resolving Live API runtime issues. The generated client handles bidirectional
JSON frame streaming, bearer-token authentication via Application Default
Credentials (ADC), transparent session resumption, tool call responses,
mid-session context updates, and `ClientMessage` / `ServerMessage` proto
exchange.

The skill also produces a demo frontend + backend service so the user can
interactively validate the generated client (text, audio, video, transcription,
and interrupt handling).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

Before running the generation flow, verify or guide the user through the
following prerequisites (always ask for user approval before modifying host
configurations or installing system tools):

-   **Google Cloud Project & Billing**: An active Google Cloud project with a
    linked billing account (review [Gemini Enterprise Agent Platform pricing](https://cloud.google.com/products/gemini-enterprise-agent-platform/pricing)):

    ```bash
    gcloud config set project {project_id}
    ```

-   **API Enablement & IAM**: The `aiplatform.googleapis.com` API enabled on the
    project, and the caller principal granted at least Vertex AI User
    (`roles/aiplatform.user`):

    ```bash
    gcloud services enable aiplatform.googleapis.com
    ```

-   **Application Default Credentials (ADC)**: Configured on the host running
    the generated client (see [Google Cloud authentication](https://docs.cloud.google.com/gemini/platform/models/start/gcp-auth.md)):

    ```bash
    gcloud auth application-default login
    ```

-   **Regional Location**: Default to `us-central1` unless the user specifies
    another supported US or EU region (e.g., `europe-west4`; see [supported locations](https://docs.cloud.google.com/gemini/platform/resources/locations.md)).
    Live API models do **not** support the `global` endpoint.
-   **Isolated Output Directory**: A destination folder supplied by the user
    (e.g., `/tmp/liveapi_out`) where generated code, virtual environments, and
    the demo service will be written. **Never** mutate the host's system Python
    environment.
-   **Implementation Language**: Python is the default and reference language
    when the user does not specify another language.

## Supported Live API Models

-   **`gemini-3.8-live` (GA — Recommended default)**: Native audio I/O, VAD,
    affective dialog and proactive audio **always enabled by default**,
    `NON_BLOCKING` and `BLOCKING` function calling, mid-session
    `context_update`, and custom transcription vocabulary.
-   **`gemini-live-2.5-flash-native-audio` (GA)**: Native audio I/O,
    transcriptions, VAD, optional `generation_config.enable_affective_dialog`
    and `proactivity.proactive_audio`, and function calling.
-   **`gemini-3.5-transcribe-live-preview` (Preview)**: Dedicated low-latency
    speech-to-text streaming (`input_transcription` and
    `interim_input_transcription`) with `VERBATIM` and `SMART` modes and custom
    vocabulary.

## Reference Files

Load these files from `references/` on demand (do **not** treat them as
standalone skills):

-   [client_server_messages.md](references/client_server_messages.md): Wire
    protocol reference for `ClientMessage` / `ServerMessage`, model-specific
    `gemini-3.8-live` rules, and JSON examples.
-   [client_server_messages.proto](references/client_server_messages.proto):
    Proto3 schema derived from the public Live API documentation for generating
    typed `ClientMessage` and `ServerMessage` classes.
-   [session_manager.md](references/session_manager.md): Specification for
    connection lifecycle, 1-based message buffering, `go_away` handling, and
    transparent session resumption.
-   [Audio, Voice, Accent, and Quality Troubleshooting](references/troubleshooting_audio_voice.md):
    Prebuilt voice gender table, accent/locale fixes, amplitude collapse, tonal
    humming, and jitter buffering.
-   [Turns, VAD, Barge-In, and Transcriptions Troubleshooting](references/troubleshooting_turns_vad.md):
    `generationComplete` vs. `turnComplete`, `contextWindowCompression` readback
    settings, client stall nudges, backchannel gating, telephony VAD padding,
    and transcription/instruction leakage guards.
-   [Tool Calling, Safety Filters, Lifecycle, Latency, and Cost Troubleshooting](references/troubleshooting_tools_lifecycle.md):
    Typed schemas, `NON_BLOCKING` scheduling, state-machine polarity, pre-tool
    filler handling, safety filters, WebSocket `1008`/`1011` and `goAway`
    recovery, `TTFT` triage, and cost optimization.

## Steps

### Step 1: Copy the reference files

Copy `client_server_messages.md`, `client_server_messages.proto`, and
`session_manager.md` from this skill's `references/` folder into the user's
destination output folder. These files become the local source of truth for the
generated client.

### Step 2: Reconcile and compile the proto definitions

Check the public documentation linked in
[client_server_messages.md](references/client_server_messages.md). If any new
server fields are needed for the user's task, update the copied
`client_server_messages.md` and `client_server_messages.proto` in the
destination folder, and compile `client_server_messages.proto` (e.g., via
`grpc_tools.protoc` or `protoc`) into the destination folder.

### Step 3: Implement the client class and `SessionManager`

Implement a client service class in the user's chosen language that:

-   Imports the local compiled `client_server_messages.proto` types
    (`ClientMessage`, `ServerMessage`).
-   Connects over WebSockets to:
    `wss://{location}-aiplatform.googleapis.com/ws/google.cloud.aiplatform.{api_version}.LlmBidiService/BidiGenerateContent`
    where `api_version` defaults to `"v1"` (allow overriding to `"v1beta1"` for
    preview-only features such as Vertex RAG Engine).
-   Formats `setup.model` as
    `projects/{project_id}/locations/{location}/publishers/google/models/{model_id}`.
-   Serializes outgoing `ClientMessage` instances as **UTF-8 JSON text frames**
    (e.g., `google.protobuf.json_format.MessageToJson`) and parses incoming JSON
    text frames into `ServerMessage` with unknown fields ignored
    (`ignore_unknown_fields=True`). **Never** send binary protobuf bytes.
-   Implements transparent session resumption per
    [session_manager.md](references/session_manager.md) (including
    `context_window_compression.sliding_window` when sessions may exceed 15
    minutes).

> 其余上游内容见 references/overflow.md。
