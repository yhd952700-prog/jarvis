---
name: agent-platform-access-audit
description: "Audits AI agent data access, blast radius, and blocked policy operations in Google Cloud by querying Cloud Audit Logs via BigQuery. Use when investigating what resources or services an agent accessed, identifying top"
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
  upstream_path: skills/cloud/agent-platform-access-audit/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Agent Access Audit

Use this skill to audit AI agent resource accesses, blast radius, and policy
denials in Google Cloud using Cloud Audit Logs.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

Only refer to this section if a command fails. Proceed directly with the
workflow below, and **only if a `gcloud` or `bq` command fails** with an
authentication, API, billing, or `PERMISSION_DENIED` error, tell the user what
they need to do (do NOT configure or grant these yourself):

*   **Google Cloud CLI:** `gcloud` and `bq` installed
    ([installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
*   **Authentication:** Active credentials via `gcloud auth login` or `gcloud
    auth application-default login`.
*   **Active Billing Account:** The Google Cloud project must have an active
    billing account attached (required for running `bq query` jobs against
    `_AllLogs`).
*   **Enabled APIs:** `logging.googleapis.com`, `bigquery.googleapis.com`, and
    `agentregistry.googleapis.com`. If any required API is disabled, provide the
    exact enablement command:

    ```bash
    gcloud services enable logging.googleapis.com bigquery.googleapis.com agentregistry.googleapis.com --project={PROJECT_ID}
    ```
*   **IAM roles on the project:** `roles/logging.privateLogViewer`,
    `roles/bigquery.dataViewer`, `roles/bigquery.jobUser`, and
    `roles/agentregistry.viewer`.

--------------------------------------------------------------------------------

## Execution workflow

Follow these steps in order before answering any audit question:

### Step 1: Resolve the project ID (`{PROJECT_ID}`)

1.  If the user explicitly provides a Google Cloud project ID in the prompt, use
    that project ID.
2.  If the project ID is omitted from the prompt, run:

    ```bash
    gcloud config get-value project
    ```

3.  If `gcloud config get-value project` returns empty or `(unset)`, stop and
    ask the user which Google Cloud project ID to query. Never leave
    `{PROJECT_ID}` as a literal placeholder in a SQL query.

### Step 2: Resolve the exact SPIFFE principal (`{PRINCIPAL_SUBJECT}`)

Cloud Audit Logs record the agent's SPIFFE runtime identity (`principal://...`),
**not** its human-readable display name, since multiple agents in a project can
share the same display name while having different SPIFFE identities.

1.  **If the user provides a `principal://...` URI in the prompt:** Use that
    exact string as `{PRINCIPAL_SUBJECT}`.
2.  **If the user provides an agent display name (for example,
    `financial-advisor`) instead of a `principal://...` URI:** Look up the
    agent's location via Cloud Asset Inventory and then search Agent Registry to
    retrieve its SPIFFE principal before querying `_AllLogs`:

    ```bash
    LOCATION=$(gcloud asset search-all-resources \
      --scope=projects/{PROJECT_ID} \
      --query='displayName:"{AGENT_NAME}"' \
      --format="value(location)" \
      --limit=1)

    echo "Resolved location: $LOCATION"

    gcloud agent-registry agents search \
      --location="${LOCATION:-global}" \
      --project={PROJECT_ID} \
      --search-string="displayName:{AGENT_NAME}" \
      --format=json
    ```

    Extract the SPIFFE URI from
    `attributes["agentregistry.googleapis.com/system/RuntimeIdentity"]["principal"]`:

    *   **Single match:** Use its `principal://...` value as
        `{PRINCIPAL_SUBJECT}`.
    *   **IMPORTANT: Identity does NOT start with `principal://` (for example,
        starts with `sa://` or is missing):** **Stop immediately and do NOT run
        `bq query` or check `_AllLogs`.** Inform the user that the agent's
        runtime identity is not a SPIFFE ID (for example, it uses a shared
        service account `sa://...`), and that Agent Access Audit requires an
        agent with a `principal://...` SPIFFE identity.
    *   **Multiple matches with different `principal://...` URIs:** List the
        matching agents alongside their `name`, `location`, and
        `principal://...` URIs, and ask the user which specific agent to audit
        before running `bq query`.
    *   **No matches (or no agent specified):** Stop and ask the user to provide
        the agent's `principal://...` identity URI.
3.  **SQL Parameterization Rule:** Never pass a display name (such as
    `principal_subject = 'financial-advisor'`), a `LIKE` wildcard, or an
    unparameterized string literal on `principal_subject` into the SQL query.
    Always keep `@principal_subject` in the SQL `WHERE` clause and bind the
    exact `principal://...` URI via `bq query`'s
    `--parameter="principal_subject:STRING:{PRINCIPAL_SUBJECT}"` flag.

### Step 3: Select the SQL template from `references/audit-queries.md`

You **MUST** read [references/audit-queries.md](references/audit-queries.md) to
obtain the canonical SQL template and schema dictionary. Select the template
matching the user's question:

User Intent                                                                      | Section in `references/audit-queries.md`                           | Key Output Columns
:------------------------------------------------------------------------------- | :----------------------------------------------------------------- | :-----------------
**Inspect individual data access operations, methods, or target resources**      | **Section 2 — Scenario 1: Data access audit logs**                 | `log_time`, `original_principal`, `operation` (`DATA_READ`, `DATA_WRITE`, `BLOCKED_READ`), `method_name`, `target_resource`
**Top 5 Google Cloud services accessed (read vs. write counts)**                 | **Section 3 — Scenario 2, Query 2A: Top 5 Google Cloud Services Accessed** | `service`, `read_value`, `write_value`
**Top 5 callers / principals invoking or delegating to the agent**               | **Section 3 — Scenario 2, Query 2B: Top 5 Originating Principals** | `formatted_principal` (`agent:`, `serviceAccount:`, `human:`), `invocation_count`
**Access activity breakdown over time by permission category**                   | **Section 3 — Scenario 2, Query 2C: Access Activity Over Time**    | `timestamp`, `DATA_READ`, `DATA_WRITE`, `ADMIN_READ`, `ADMIN_WRITE`
**Investigate `PERMISSION_DENIED` (`status.code = 7`) or VPC-SC vs. IAM blocks** | **Section 4 — Scenario 4: Blocked data access attempt logs**       | `log_time`, `block_reason`, `attempted_operation`, `attempted_method_name`, `attempted_target_resource`
**Custom follow-up filters (e.g., filtering by resource or method)**             | **Section 5 — Cloud Audit Logs (`_AllLogs`) schema dictionary**    | Combine canonical template with exact column paths from the dictionary

*   **Time-Window Rule:** If the user specifies a time window (e.g., "last 24
    hours" or "last 30 days"), append the `logs.timestamp >= TIMESTAMP_SUB(...)`
    filter shown in `references/audit-queries.md`. If the user does not specify
    a time window, default to the **last 7 days** (`INTERVAL 7 DAY`) and state
    this default in your response (note: data is typically only available for
    the last 30 days).

### Step 4: Resolve the linked BigQuery dataset and execute `bq query`

Because `bq query` reads Cloud Audit Logs through a linked BigQuery dataset on
the `_Default` log bucket, you must resolve the linked dataset ID (`{LINK_ID}`)

> 其余上游内容见 references/overflow.md。
