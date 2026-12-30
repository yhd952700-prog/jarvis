---
name: google-cloud-solution-event-driven-decoupling
description: "Break a distributed monolith or tightly coupled service chain apart with asynchronous messaging on Pub/Sub so services scale and fail independently. This skill uses **progressive disclosure** across *"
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
  upstream_path: skills/cloud/google-cloud-solution-event-driven-decoupling/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Event-driven decoupling with Pub/Sub

Break a distributed monolith or tightly coupled service chain apart with
asynchronous messaging on Pub/Sub so services scale and fail independently.
This skill uses **progressive disclosure** across **Phases 0–5** (with Phase 0
inline below and modular `references/` files for Phases 1–5): run the full
end-to-end migration sequence for architecture journeys, or load **only** the
single phase reference needed for a focused design, code, or troubleshooting
request.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Progressive disclosure: load only the phase you need

| Phase & module | Reference to load | Produces | Load when |
| --- | --- | --- | --- |
| **0. Frame the goal** | Inline in `SKILL.md` (see [End-to-end workflow and phase gates](#end-to-end-workflow-and-phase-gates)) | Business outcome, runtime/DB constraints, measurable acceptance criteria | Starting any end-to-end decoupling journey before design begins |
| **1. Assess** (Synchronous coupling assessment) | [Coupling assessment & transaction boundaries](references/phase1-coupling-assessment.md); plus [Go & SQL outbox, post-commit, and bulkheads](references/phase1-outbox-and-bulkheads-go.md) when authoring producer/outbox code | Measured baseline, call graph, transaction cut, outbox vs state-marker decision, event catalog, bulkhead plan | Auditing synchronous HTTP/gRPC/DB chains, Cloud Trace / Cloud SQL lock waits, dual writes, schema freezes, reference-lookup caching, or deciding what becomes an event |
| **2. Design messaging** (Pub/Sub topic and subscription design) | [Pub/Sub topology, flow-control sizing, DLQ, and claim-check](references/phase2-pubsub-topology-and-sizing.md) | Domain topics vs dedicated topics, subscription filters, dead-letter policy + service-agent IAM, backoff, DB-bounded flow control, 10 MB claim-check | Sizing `MaxOutstandingMessages`, ack deadlines, or retry delays; choosing filtered vs per-event topics; handling payloads near/above 1–10 MB; or fixing DLQ delivery |
| **3. Build consumers** (Event-driven workflow triggering) | [Consumer ack/nack matrix, SIGTERM drain, GKE HPA, and Cloud Run](references/phase3-consumer-and-autoscaling.md) | Idempotent Go dispatcher, sentinel-error ack/nack/quarantine matrix, single-deadline SIGTERM drain, GKE `autoscaling/v2` HPA, Cloud Run / Eventarc / Cloud Run functions (`--retry`) | Writing or reviewing consumer handlers, fixing rollout `context canceled` or duplicate bugs, scaling GKE on `num_undelivered_messages`, or configuring Cloud Run / Eventarc triggers |
| **4. Observe** (Distributed trace instrumentation) | [OpenTelemetry propagation, OTLP export, and Cloud Logging correlation](references/phase4-distributed-tracing.md) | `otelhttp`/`otelgrpc` wrapping, Pub/Sub built-in tracing or attribute carrier, `telemetry.googleapis.com:443` OTLP + Cloud Run sampler, `slog` correlation, `InMemoryExporter` tests | Propagating traces across Pub/Sub, instrumenting synchronous HTTP/gRPC-only services, fixing missing Cloud Run traces or unlinked `slog` logs, or **before Phase 1** when a service has no traces |
| **5. Cut over & validate** (Cut-over & acceptance) | [Solution checklist and hand-off template](references/solution-checklist.md) | Phase gate table, event catalog template, budget worksheet, observable acceptance checks | Defining measurable acceptance criteria, tracking phase hand-offs, executing Strangler dual-run cut-over, or validating post-cut-over gates |

**Routing rules**:

-   **End-to-end requests**: run Phases 0–5 sequentially, loading each phase's
    reference only when that phase begins. Two exceptions apply:
    -   *Greenfield consumers*: run Phases 3 and 4 together so new consumers
        ship with distributed tracing from day one.
    -   *Missing observability*: if the user's primary problem is missing
        latency visibility or absent distributed traces, run Phase 4
        ([references/phase4-distributed-tracing.md](references/phase4-distributed-tracing.md))
        first to establish a trace baseline before proposing Pub/Sub changes,
        then resume Phases 1–3.
-   **Focused single-phase requests**: load **only** the matching phase
    reference, name which phase file applies, and never dump unrelated phases:
    -   *Flow-control / subscription configuration questions*
        (`MaxOutstandingMessages`, ack deadline, `max-delivery-attempts`,
        backoff): load **only** Phase 2
        ([references/phase2-pubsub-topology-and-sizing.md](references/phase2-pubsub-topology-and-sizing.md)).
        Relate flow control to the database connection pool and ack deadline to
        the per-message processing timeout; do **not** present the Phase 1
        coupling matrix, Transactional Outbox, or Phase 3 consumer handler code.
    -   *Consumer handler ack/nack questions*: load **only** Phase 3
        ([references/phase3-consumer-and-autoscaling.md](references/phase3-consumer-and-autoscaling.md)).
        Provide the handler logic (never provisioning commands alone) and note
        that the subscription ack deadline must exceed the handler's processing
        timeout.
-   **Non-Go languages and other SQL engines**: Phases 1, 3, and 4 provide
    compiled Go (`cloud.google.com/go/pubsub/v2`, `database/sql`, OpenTelemetry
    Go) and PostgreSQL reference code, while Phase 2 maps flow-control fields
    across Go, Python, Java, and Node.js. When the user's workload uses another
    language (such as Java, Python, or Node.js) or database (such as MySQL or
    Oracle), keep every architectural invariant and phase gate unchanged,
    translate the patterns into idiomatic SDK and SQL constructs for the
    requested stack, and state explicitly that you are adapting the Go reference
    patterns.

## Prerequisites

Use the Google Cloud CLI (install guide:
https://docs.cloud.google.com/sdk/docs/install-sdk.md) and, for GKE,
`kubectl`. Never install host tools or grant IAM bindings without explicit user
approval: both alter the user's host or production access. If `gcloud` is
unavailable, produce design artifacts, code, Kubernetes YAML, or Terraform
directly.

1.  **Billing** is attached to `{project_id}`. Pub/Sub, Cloud Trace, and Cloud
    Logging have free allotments, but an active billing account is still
    required (https://cloud.google.com/pricing,
    https://cloud.google.com/pubsub/pricing,
    https://cloud.google.com/run/pricing,
    https://cloud.google.com/kubernetes-engine/pricing,
    https://cloud.google.com/stackdriver/pricing).
2.  **Project, region, authentication, and APIs** (default `us-central1`,
    https://cloud.google.com/about/locations):

    ```bash
    gcloud config set project {project_id}
    gcloud config set compute/region {region}
    gcloud auth login                            # Local CLI
    gcloud auth application-default login        # SDK / ADC; workloads use Workload Identity Federation for GKE or GOOGLE_APPLICATION_CREDENTIALS
    gcloud services enable pubsub.googleapis.com cloudtrace.googleapis.com telemetry.googleapis.com logging.googleapis.com monitoring.googleapis.com
