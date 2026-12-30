---
name: integration-connectors-troubleshooting
description: "Diagnose and recover Google Cloud Integration Connectors connections that fail provisioning, enter `ERROR` or `AUTHORIZATION_REQUIRED`, fail schema discovery, return HTTP 403 or HTTP 429, stall on eve"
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
  upstream_path: skills/cloud/integration-connectors-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Integration Connectors Troubleshooting

Diagnose and recover Google Cloud Integration Connectors connections that fail
provisioning, enter `ERROR` or `AUTHORIZATION_REQUIRED`, fail schema discovery,
return HTTP 403 or HTTP 429, stall on eventing subscriptions, or generate
unexpected node charges.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Progressive Disclosure (Context Efficiency)

-   After reading `references/attribution.md`, execute **Step 1**
    (`connections.get?view=FULL`) **before** reading any other files in
    `references/`.
-   Only read the single domain reference file (`auth-and-iam.md`,
    `schema-and-eventing.md`, or `scaling-logging-and-billing.md`) that matches
    the confirmed failure layer from Step 1. Do not pre-read unrelated reference
    files or sibling skills unless handing off.

## Tooling and Scope Boundaries

-   **REST is the interface for Integration Connectors.** There is no
    `gcloud connectors` command group. Query control-plane resources via
    `https://connectors.googleapis.com/v1/...` and data-plane runtime actions
    and entities via `https://connectors.googleapis.com/v2/...` using `curl`
    with `gcloud auth print-access-token`.
-   **Standard `gcloud` commands apply** for authentication (`gcloud auth`), API
    enablement (`gcloud services`), IAM (`gcloud projects`, `gcloud iam`),
    Secret Manager (`gcloud secrets`), Cloud Logging (`gcloud logging read`),
    and VPC Service Controls (`gcloud access-context-manager`).
-   **Regional vs. global scope.** Connections, endpoint attachments, and
    regional settings live in a specific Google Cloud `LOCATION` (for example
    `us-central1`), whereas `providers` / `connectorVersions`, DNS managed
    zones, and custom connectors live under `locations/global`. If the
    connection's region is unknown, list connections in the user's primary
    region or check
    [Integration Connectors locations](https://docs.cloud.google.com/integration-connectors/docs/locations.md).
-   **Sibling skills:**
    -   Use `integration-connectors-network-troubleshooting` when a connection
        fails with CData transport codes (`[10001]` `ECONNREFUSED`, `[10002]`
        `EHOSTUNREACH`, `[10003]` proxy auth, `[10004]` `ETIMEDOUT`, `[10005]`
        `ECONNRESET`), URL scheme validation errors, Private Service Connect
        `PENDING` attachments, Cloud SQL Direct Private Service Connect SSL
        constraints, load balancer/NEG routing drops, or Cloud DNS
        `UnknownHostException` / `UnresolvedAddressException`.
    -   Use `application-integration-troubleshooting` when the connection itself
        is healthy (`ACTIVE`) and you need to debug workflow execution states,
        task retries, suspensions, or triggers.

## Safety and Confirmation Rules

-   **Read-only checks run freely:** `connections.list`, `connections.get`
    (`?view=FULL`), `connectorVersions.get`, `operations.list`,
    `operations.get`, `connectionSchemaMetadata` get calls, runtime v2
    `actions.list` / `entityTypes.list`, `gcloud secrets get-iam-policy`,
    `gcloud projects get-iam-policy`, and `gcloud logging read`.
-   **State-changing actions require explicit user confirmation.** Before
    modifying host CLI state (`gcloud auth login`, `gcloud config set project` —
    prefer passing `--project="PROJECT_ID"` explicitly on commands), enabling
    APIs (`gcloud services enable`), patching a connection (`connections.patch`,
    including `suspended`, `nodeConfig`, `logConfig`, `authConfig`, or
    `authOverrideEnabled`), refreshing schema metadata (`:refresh`), repairing
    eventing (`:repairEventing`), executing runtime v2 write actions or custom
    SQL (`:executeSqlQuery`), or modifying IAM/Secret Manager policies, show the
    exact command and wait for user approval.
-   **Never delete connections or secrets** to "reset" a broken state unless the
    user explicitly asks; deleting a connection breaks referencing Application
    Integration tasks and drops its provisioned runtime endpoint, OAuth
    authorizations, and event subscriptions.

## Prerequisites and Setup Check

-   **CLI and evidence-mode fallback:** Requires `curl` and the Google Cloud CLI
    ([install gcloud](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
    If `gcloud` or live project access is unavailable, proceed in evidence mode
    by asking the user for the `connections.get?view=FULL` JSON output, error
    messages, and relevant Cloud Logging entries.
-   **Billing and pricing:** Ensure the Google Cloud project has an active
    billing account attached; active Integration Connectors connections incur
    per-node-hour charges beyond any applicable free tier (see
    [Google Cloud Pricing](https://cloud.google.com/pricing)).
-   **Operator IAM roles (read-only diagnostics):** Ensure the troubleshooting
    identity holds `roles/connectors.viewer`, `roles/logging.viewer`,
    `roles/monitoring.viewer`, `roles/secretmanager.viewer`,
    `roles/serviceusage.serviceUsageViewer`, and `roles/iam.securityReviewer`
    (for read-only `get-iam-policy` checks on projects and cross-project service
    accounts).

```bash
# Confirm active project context and project number (prefer --project over mutating gcloud config;
# ask user before running `gcloud auth login` or `gcloud config set project "PROJECT_ID"`)
gcloud config get-value project
gcloud projects describe "PROJECT_ID" --format="value(projectNumber)"

# Verify required APIs are enabled (enable missing APIs after user confirmation via:
# gcloud services enable connectors.googleapis.com secretmanager.googleapis.com --project="PROJECT_ID")
gcloud services list --enabled --project="PROJECT_ID" \
  --filter="config.name:(connectors.googleapis.com OR secretmanager.googleapis.com)"
```

## Symptom-to-Diagnosis Triage Matrix

Symptom / Error                                                                                                         | Primary Layer                                                      | Go To
----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | -----
`ConnectionStatus.state` is `ERROR` with `401`, `403`, `invalid_grant`, `AccessDenied`, or Secret Manager IAM error     | Connection → Backend Auth or Secret Manager IAM                    | [Step 2](#step-2-diagnose-connection-auth-secret-manager-and-cross-project-iam) and [Auth and IAM](references/auth-and-iam.md)
`ConnectionStatus.state` is `AUTHORIZATION_REQUIRED`                                                                    | OAuth 2.0 consent flow incomplete or refresh token expired/revoked | [Step 2](#step-2-diagnose-connection-auth-secret-manager-and-cross-project-iam) and [OAuth 2.0 Flows](references/auth-and-iam.md#hop-2-oauth-20-flows-and-authorization_required)
