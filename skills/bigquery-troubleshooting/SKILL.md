---
name: bigquery-troubleshooting
description: "Provides diagnostic workflows and step-by-step root-cause analysis procedures for actively broken, failing, or slow BigQuery jobs, 403 Access Denied, PERMISSION_DENIED, or 401 UNAUTHENTICATED errors (IAM, authorized"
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
  upstream_path: skills/cloud/bigquery-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Troubleshooting

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites & Environment Setup


1.  **Google Cloud CLI**: Ensure the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md.txt) is
    installed and configured.
2.  **Project Selection**: Set the active Google Cloud project:

    ```bash
    gcloud config set project {project_id}
    ```

3.  **API Enablement**: Ensure BigQuery and Cloud Monitoring APIs are enabled:

    ```bash
    gcloud services enable bigquery.googleapis.com monitoring.googleapis.com
    ```

    *Optional (for Identity and Access Management (IAM) diagnosis)*:
    Ensure Policy Troubleshooter (`policytroubleshooter.googleapis.com`) and
    Cloud Logging (`logging.googleapis.com`) APIs are enabled.

4.  **Authentication**: Authenticate the environment:
    *   `bq` command-line tool commands (`bq show -j`): `gcloud auth login`
    *   SDKs and automated diagnostic scripts:
        `gcloud auth application-default login`
    *   Service accounts: Set
        `GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"`

5.  **Cloud Billing & IAM Roles**:
    *   Verify an active Cloud Billing account is attached to
        `{project_id}`.
    *   Ensure appropriate IAM roles:
        *   `roles/bigquery.jobUser`: Executing diagnostic queries and
            inspecting your own jobs via the `bq` tool
            (`bq show -j`, `bq ls -j`); pair with read roles below to query
            `INFORMATION_SCHEMA`.
            (`JOBS_BY_USER`, `JOBS_TIMELINE_BY_USER`) and executing
            diagnostic queries (supersedes `roles/bigquery.jobUser`).
        *   `roles/bigquery.metadataViewer`: Inspecting table, dataset,
            and storage metadata (`TABLE_STORAGE`,
            `TABLE_STORAGE_USAGE_TIMELINE`, `TABLES`,
            `SCHEMATA_OPTIONS`).
        *   `roles/bigquery.resourceViewer` or `roles/bigquery.admin`:
            Inspecting any user's job (`bq show -j`), project-, folder-,
            or organization-level jobs at the matching resource scope,
            and reservation, capacity commitment, and assignment
            Enabling `TABLE_STORAGE` opt-in via `ALTER PROJECT` requires
            `roles/bigquery.admin`.
        *   `roles/monitoring.viewer`: Reading Cloud Monitoring metrics.
        *   `roles/billing.viewer` (on the Cloud Billing account):
            Viewing Cloud Billing reports and SKU cost attribution.
        *   *Optional (for Access & IAM diagnosis)*:
            `roles/iam.securityReviewer` and `roles/iam.denyReviewer` (on
            the organization) plus `roles/serviceusage.serviceUsageConsumer`
            (on the billing project) for Policy Troubleshooter, and
            `roles/logging.viewer` (plus `roles/logging.privateLogViewer`
            for Data Access logs) to read Cloud Audit Logs.

6.  **Companion Skills Installation**:
    This skill is part of a 3-pillar operations suite (`bigquery-observability`,
    `bigquery-optimization`, `bigquery-troubleshooting`). If any companion skill
    is not yet installed in your environment, install the full suite:

    ```bash
    npx skills add google/skills --skill bigquery-observability --skill bigquery-optimization --skill bigquery-troubleshooting
    ```

    *(If `bigquery-observability` is not installed, use the self-contained
    baseline formulas and query templates provided directly in the reference
    sections below).*

## Workflow

1.  **Scope & Symptom Identification:** Identify the primary symptom, target
    `project_id` (and `{billing_project_id}` when distinct), `region`,
    `reservation_id`, or `job_id`, and domain (Identity and Access Management
    (IAM), Performance, Compute Cost, or Storage Cost). If the request falls
    outside incident diagnosis or asks for a sibling domain, follow **Routing
    Boundaries** below.
2.  **Telemetry Tool Selection:** Follow the tool-selection guidance in the
    [BigQuery observability skill](../bigquery-observability)
    (REST API `bq show --location='{location}' -j -- '{project_id}:{job_id}'`
    for single-job stage bottlenecks or errors vs. `INFORMATION_SCHEMA` for
    system-wide factors). Diagnostic workflows, symptom-to-cause mappings, key
    tables/fields, CLI triage commands, and remediation levers are fully defined
    in this skill. For pre-composed SQL query templates and full schema
    dictionaries, consult `bigquery-observability`.
3.  **Open-Ended Triage (Stage 1 Baseline Scan & Conversational Gate):** When
    the user inquiry is open-ended or vague (e.g. *"Why is BigQuery slow
    today?"* or *"Why did my bill spike?"*), execute a bounded high-level
    baseline scan to isolate the affected domain before drilling into deep-dive
    diagnostics:
    *   **Bounded Initial Scan:** Follow the baseline scan guidance in the
        corresponding domain reference under **Domain References**. Ensure
        initial queries are strictly bounded (e.g. 7-day Period-over-Period with
        partition and job-type filters; `±5` min UTC window with `--limit=10`
        and multi-entry disambiguation for unspecified Cloud Audit Logs errors;
        for unspecified cost spikes, scan the 3 primary vectors: On-Demand TiB,
        overhead minimal.
    *   **Conversational Gate:** Factually summarize high-level baseline
        findings first and propose 2–3 focused drill-down options rather than
        dumping downstream sub-vector queries unsolicited.
4.  **Domain Deep Dive & Comparative Analysis:** Execute the step-by-step
    diagnostic workflow defined in the corresponding domain reference file
    listed under **Domain References** below, then run the corresponding query
    from the [BigQuery observability skill](../bigquery-observability) following
    its `INFORMATION_SCHEMA` best practices to isolate the root cause via
    comparative analysis against a normal baseline.

## Access & IAM Context: Policy Troubleshooter Plus 7 Governance Layers

For `403 Access Denied`, `PERMISSION_DENIED`, or `401 UNAUTHENTICATED` failures
and pre-flight access checks (*"Can user X run SQL / load / export / copy Y?"*),
start with the
[Access Triage, IAM, Perimeters & CMEK guide](references/access_triage_iam.md),
and load the
[Operations, Data Governance & Connectors guide](references/access_operations_governance.md)
**only** when the error or pre-flight check involves operation-specific `QUERY`,
`LOAD`, `EXTRACT` (`EXPORT`), or `COPY` (`CLONE`/`SNAPSHOT`) rules,
External/BigLake/Iceberg/BigQuery Omni connections, Column-Level Security (CLS),
Row-Level Security (RLS), BigQuery sharing (formerly Analytics Hub), BigQuery
Studio, Transfers, or Drivers:

-   **Inconclusive Base IAM:** Whenever IAM policy evaluation returns
    `*UNKNOWN_*` or `403`, walk the accessible hierarchy manually (Resource →
    Parent → Project → Folder → Organization) and record any unreadable scopes,
    groups, or roles (`*UNKNOWN_*` or `403`) as `UNVERIFIED`.
-   **Beyond Base IAM (`CAN_ACCESS` Paradox):** IAM `CAN_ACCESS` does not
    guarantee BigQuery will allow the request. Always check the implicated
    BigQuery governance layers across Masked 404s, Authorized Objects (and stale
    UUIDs), IAM v2 Deny / Boundaries / organization policies, VPC Service
    Controls / Edition gates, customer-managed encryption keys (CMEK),

> 其余上游内容见 references/overflow.md。
