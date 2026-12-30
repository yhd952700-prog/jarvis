---
name: bigquery-observability
description: "Provides data-retrieval best practices, tool selection guidance, and performant SQL query syntax for BigQuery telemetry across INFORMATION_SCHEMA, Cloud Monitoring, and the REST API. Use when the telemetry to fetch is already"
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
  upstream_path: skills/cloud/bigquery-observability/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Observability

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Tool Selection

<!-- mdformat off -->

| Tool | Primary Use Cases | Strengths & Capabilities | When to Avoid / Limitations |
| --- | --- | --- | --- |
| **`INFORMATION_SCHEMA`** | Historical analysis, cohort comparison (`normalized_literals`), discovery of fast/slow windows, reservation/project timelines, multi-job aggregates, cost/billing tracing. | Flexible SQL querying across `JOBS`, `JOBS_TIMELINE`, and `RESERVATIONS`; supports custom time windows and grouping. | Avoid for high-frequency real-time polling or single-job point-lookups (can consume slots and take seconds to execute). |
| **REST API (BigQuery API `jobs` / BigQuery Reservation API `reservations`)** | Single-job point-lookup, real-time stage bottleneck diagnosis, automated pipeline status checks, reservation/capacity commitment configuration inspection (`reservations.get`, `reservations.list`). | Zero-SQL overhead, fast REST/CLI point-lookups (`bq show -j`, `bq show --reservation`), instant access to `performanceInsights`, `queryPlan`, and structural metadata. | Avoid for aggregate analysis across thousands of jobs, cross-project historical comparison, or system timeline aggregations. |
| **Cloud Monitoring (Metrics Explorer / Charts)** | Real-time alerting, fleet-wide dashboards, continuous slot utilization tracking, high-level SLA/SLO monitoring. | Out-of-the-box charts for slot utilization, query throughput, `PENDING` queue depth, and execution latency; low-latency alerting without running queries. | Avoid for SQL-level debugging, individual query text inspection, or stage-level execution detail. |

<!-- mdformat on -->

## Prerequisites & Environment Setup

Google Cloud environment and project are configured:

1.  **Google Cloud CLI**: Ensure the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md.txt) is
    installed and configured.
2.  **Project Selection**: Set the active Google Cloud project:

    ```bash
    gcloud config set project {project_id}
    ```

3.  **API Enablement**: Ensure the BigQuery and Cloud Monitoring APIs are
    enabled:

    ```bash
    gcloud services enable bigquery.googleapis.com monitoring.googleapis.com
    ```

4.  **Authentication**: Authenticate the environment:
    *   CLI queries and `bq` command-line tool commands: `gcloud auth login`
    *   SDKs and automated client tools:
        `gcloud auth application-default login`
    *   Service accounts: Set
        `GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"`

5.  **Cloud Billing & Identity and Access Management (IAM) Roles**:
    *   Verify an active Cloud Billing account is attached to
        `{project_id}`.
    *   Ensure appropriate IAM roles:
        *   `roles/bigquery.jobUser`: Submitting queries, own-job CLI
            fallback (`bq ls -j`, `bq show -j`), and reading
            `PROJECT_OPTIONS` (pair with read roles below to query
            `INFORMATION_SCHEMA`).
            (`JOBS_BY_USER`, `JOBS_TIMELINE_BY_USER`, `SESSIONS_BY_USER`)
            and submitting queries (supersedes `roles/bigquery.jobUser`).
        *   `roles/bigquery.metadataViewer`: Inspecting table, dataset,
            and storage metadata (`TABLES`, `COLUMNS`, `TABLE_STORAGE`,
            `TABLE_STORAGE_USAGE_TIMELINE`, `SCHEMATA`,
            `SCHEMATA_OPTIONS`).
        *   `roles/bigquery.resourceViewer` or `roles/bigquery.admin`:
            Querying project-, folder-, or organization-level jobs at
            the matching resource scope, and reservation, capacity
            administration project.
        *   `roles/recommender.viewer` (optional): Querying
            `RECOMMENDATIONS` and `INSIGHTS` views (dataset IAM
            recommendations also require `iam.roles.get`/`list` and
            `bigquery.datasets.getIamPolicy`).
        *   `roles/monitoring.viewer`: Reading Cloud Monitoring metrics.

6.  **Companion Skills Installation**:
    This skill is part of a 3-pillar operations suite (`bigquery-observability`,
    `bigquery-optimization`, `bigquery-troubleshooting`). If any companion skill
    is not yet installed in your environment, install the full suite:

    ```bash
    npx skills add google/skills --skill bigquery-observability --skill bigquery-optimization --skill bigquery-troubleshooting
    ```

## Workflow

1.  **Single-Job Point-Lookup (Zero-SQL Overhead):** For single-job slowness or
    inspection, always prioritize the REST API or CLI (`bq show -j`) first. It
    provides zero-SQL overhead and fast point-lookups for internal stage
    bottlenecks (`performanceInsights`, `queryPlan`, shuffle spill).

    ```bash
    bq show --location='{location}' -j -- '{project_id}:{job_id}'
    ```

2.  **Diagnostic Transition Logic:** If no job-level issues are found (e.g. no
    clear internal bottlenecks), the investigation should transition to
    system-level `INFORMATION_SCHEMA` queries (such as `JOBS_TIMELINE` or
    `RESERVATIONS_TIMELINE`) to check for broader issues like slot contention,
    queueing delay, or noisy neighbors.

## Best Practices for Writing `INFORMATION_SCHEMA` Queries

Every query against a BigQuery `INFORMATION_SCHEMA` view must be qualified with
either a **region qualifier** or a **dataset qualifier**, optionally prefixed by
a **project qualifier**.

### Qualification Syntax & Scope Matching

1.  **Region-Qualified Syntax:**

    ```googlesql
    `{project_id}`.`region-{region}`.INFORMATION_SCHEMA.{view}
    ```

    *Example:* ``FROM `my-project`.`region-us`.INFORMATION_SCHEMA.JOBS``

    `RESERVATIONS*`, `CAPACITY_COMMITMENTS*`, `TABLE_STORAGE*`,
    `STREAMING_TIMELINE*`). The client query execution location MUST match the
    `region-{region}` qualifier (or BigQuery throws: `Not found: Table
    {project_id}:region-{region}.INFORMATION_SCHEMA.{view} was not found in
    location {location}`).

2.  **Dataset-Qualified Syntax:**

    ```googlesql
    `{project_id}`.`{dataset_id}`.INFORMATION_SCHEMA.{view}
    ```

    *Example:* ``FROM `my-project`.`analytics`.INFORMATION_SCHEMA.TABLES``

    *Applies to:* Dataset-scoped views (`PARTITIONS`, `SEARCH_INDEXES`,
    `SEARCH_INDEX_COLUMNS`, `SEARCH_INDEX_OPTIONS`,
    `SEARCH_INDEX_COLUMN_OPTIONS`, `VECTOR_INDEXES`, `VECTOR_INDEX_COLUMNS`,
    `VECTOR_INDEX_OPTIONS`, `TABLE_CONSTRAINTS`, `KEY_COLUMN_USAGE`;
    `SEARCH_INDEXES_BY_ORGANIZATION` uses `region-`). Never use `region-` with
    `PARTITIONS`, dataset-level `SEARCH_INDEX*` views (which fail with
    `Not found`), or `VECTOR_INDEX*` views (which silently return 0 rows);
    prefer `{dataset_id}` for `TABLE_CONSTRAINTS` and `KEY_COLUMN_USAGE` per
    public documentation.

3.  **Dual-Scoped Views:** Views like `TABLES`, `TABLE_OPTIONS`,
    `TABLE_SNAPSHOTS`, `COLUMNS`, `COLUMN_FIELD_PATHS`, `VIEWS`,
    `MATERIALIZED_VIEWS`, `ROW_ACCESS_POLICIES`, `ROUTINES`, `ROUTINE_OPTIONS`,
    and `PARAMETERS` can be qualified with either `{dataset_id}` or
    `region-{region}` depending on whether dataset or region-wide analysis is
    required.

4.  **Project Qualifier (`{project_id}`):** Optional. If omitted, queries
    default to the project in which the query is executing. Specifying a project
    qualifier on organization-level views (e.g. `JOBS_BY_ORGANIZATION`) has no
    impact on results.


> 其余上游内容见 references/overflow.md。
