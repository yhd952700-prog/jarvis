---
name: apigee-agent-gateway-governance
description: "Stands up an Apigee API proxy that a Google Cloud Agent Gateway calls as an ext-proc (Service Extension) callout on an agent's LLM traffic, to meter token usage per model, extract caller identity, and apply Model Armor prompt"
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
  upstream_path: skills/cloud/apigee-agent-gateway-governance/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Apigee as an Agent Gateway Service Extension

Wires an Apigee proxy in as an **ext-proc callout** on a GCP Agent Gateway. The
proxy is a **no-route processor, not an API proxy**: it has a `RouteRule` with
no `TargetEndpoint` (no backend), runs identity/request checks in the Request
flow and token counting and response steps in the Response flow, and returns a
verdict.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Modes and planning

You build the proxy; the user does not. **Two modes, one schema — decide which
before anything else, and state it:**

-   **Prod mode** (input file present): the file is the contract. Every value
    comes from it; a missing or malformed field is a refusal, never a default.
-   **Dev mode** (no input file; user describes an outcome): apply documented
    defaults, present a plan with durations and wait for approval, start with
    identity and metering only, and write `apigee-agent-gateway-governance.yaml`
    at the end as the handoff.

Schema: `assets/apigee-agent-gateway-governance.example.yaml`. Modes, defaults,
durations, cost disclosure, and interlocks: [Modes](references/modes.md) —
**read it before you start.**

**Colour the plan's ACTION column** (green `REUSE`, cyan `CREATE`/`RESERVE`,
yellow `APPEND`/`MODIFY`; full palette in [Modes](references/modes.md)). Yellow
is the only signal that a resource the user already owns is being changed.

## Prerequisite: where the agent runs

Verify this **before** building anything — getting it wrong fails silently while
every build step succeeds and no traffic arrives.

-   **Use Agent Runtime** created with `agent_gateway_config` /
    `agent_to_anywhere_config` (SDK-only at creation time; no `gcloud` or
    console path). The orchestrator builds client-side PSC, routing, DNS, and
    cert trust. See
    [Route traffic through Agent Gateway](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/runtime/agent-gateway-runtime-deploy.md)
    and [Networking](references/networking-psc.md).
-   **Set `GOOGLE_API_PREVENT_AGENT_TOKEN_SHARING_FOR_GCP_SERVICES: "False"` in
    the agent's `env_vars`**, or every invocation 401s on the agent's own
    `sessions.create` before user code runs (invisible at deploy time; see
    [Gotchas](references/gotchas.md), Agent Gateway).

Do not explain how to build an agent or list unsupported compute unprompted.

## Tool versions

Do not assume these are installed or current:

Tool                                         | Minimum     | Why
-------------------------------------------- | ----------- | ---
`gcloud`                                     | **588.0.0** | `apigee apis import --from-template` is GA here; older SDKs need `gcloud beta`
`google-cloud-aiplatform[agent_engines,adk]` | `>=2.1,<3`  | Agent Runtime client used to bind the agent to the gateway
`google-adk`                                 | `>=2.9,<3`  | Only if building a test agent with ADK

**On `gcloud` >= 588.0.0: every feature must keep its `uid`, and the template
must never declare `endpoints` or `targets`** — breaking either still compiles
and deploys silently ([Gotchas](references/gotchas.md), Authoring (AFT)).

```bash
gcloud version | head -1          # confirm >= 588.0.0; else gcloud components update
pip install "google-cloud-aiplatform[agent_engines,adk]>=2.1,<3" "google-adk>=2.9,<3"
```

interpreter).

## Execution model

Three layers (not stylistic):

Layer                 | Used for                                               | Why
--------------------- | ------------------------------------------------------ | ---
**AFT YAML template** | the proxy itself                                       | version-controlled, reviewable, diffable
**`gcloud`**          | PSC, DNS, AuthzExtension, AuthzPolicy                  | native commands exist
**REST (`curl`)**     | env properties, envgroups, deployments, debug sessions | no `gcloud` equivalent today

The customer owns **one** input file
(`assets/apigee-agent-gateway-governance.example.yaml`). Never hand-edit the
generated proxy: regenerate it.

Steps 1, 3, and 4 are order-dependent and fail misleadingly when run manually;
the script preserves the properties map, polls the async operation, and exits
non-zero if the deployment is not `EXTENSIBLE`:

```bash
  --template assets/apigee-proxy-template.yaml [--service-account "$SA"] [--yes] \
  [--index-endpoint-id ID --index-id ID --sc-project P --sc-region R --embeddings-model M]
```

Run without `--yes` first to show the plan; re-run with `--yes` after approval.
Pass the Vector Search flags at deploy time (do not hand-edit those three IDs
into `assets/feature-semantic-cache.yaml`, which bypasses leftover-placeholder
for step 0.

## Inputs to resolve first

Prerequisites (SDK 588+, project, billing, APIs, region, auth, IAM):
[Setup](references/setup.md). Prod mode: every value comes from the input file;
a missing or empty required field is a hard refusal — name it and stop, never
invent a value ([Modes](references/modes.md), Hard refusal). Dev mode: apply
the [Modes](references/modes.md) defaults and ask only for values that have no
default (Modes, What you ask for):

-   `project`, `region`
-   `apigee.org`, `apigee.environment`, `apigee.envgroup`, `apigee.hostname`,
    `apigee.proxy`
-   `network.vpc`, `network.subnet`, `network.networkAttachment`
-   `gateway.name`, `gateway.matchPaths` (list, one suffix per wire shape),
    `gateway.manageNetworkConfig`

Key input invariants:

-   **`matchPaths` drives two artifacts from the same list.** AuthzPolicy
    `paths[].suffix` takes each entry verbatim with leading punctuation kept
    (the outer gate: a shape missing here never reaches Apigee). The template's
    `LLM_URI_MATCH` takes `(request.uri Like "*<entry>*")` OR-ed with leading
    `:` or `/` stripped; the shipped two-entry default is
    `((request.uri Like "*generateContent*") or (request.uri Like "*chat/completions*"))`.
    Write both from the input file, never from that default when the file
    disagrees; a mismatch is invisible once deployed.
    Derive suffixes from the agent's endpoint yourself; do not ask the user to
    invent suffixes. A single-entry list is valid; dropping an entry silently
    ungoverns that shape ([Gotchas](references/gotchas.md), Runtime). There is
    no `apiShape` field — adding a shape is an `||` branch in
    `extract-model.js` plus a `matchPaths` entry.
-   **`semanticCache` is a KNOWN ISSUE whenever enabled — warn, then build.**
    The cache key is the prompt embedding alone (no caller, no model, no shape),
    so hits cross callers and across shapes return an empty HTTP 200 (or
    wrong-model body within one shape). Warn whenever caching is enabled, then
    build ([Modes](references/modes.md), [Gotchas](references/gotchas.md)).
-   **Three places carry the callout hostname and must match identically:**
    Apigee envgroup, AuthzExtension `authority`/`service`, and private DNS A
    record. The AuthzExtension is inert until the host resolves and the proxy is
    deployed ([Gotchas](references/gotchas.md), Runtime). Set all three from one
    value yourself; do not ask the user. When a callout never lands, check this
    first.

## Workflow

Steps are documented below for diagnosis; prefer the scripts for execution.

### 0. Gateway: route into the VPC


> 其余上游内容见 references/overflow.md。
