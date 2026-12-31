---
name: bigquery-optimization
description: "Provides workflows to optimize BigQuery environments (capacity planning, editions), storage assets (partitioning, clustering, storage lifecycles, billing models), and SQL queries. Use when optimizing cost, modeling Edition"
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
  upstream_path: skills/cloud/bigquery-optimization/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Optimization Workflow

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites & Environment Setup

Before executing optimization analyses, evaluating editions, or applying DDL
modifications:

1.  **Google Cloud CLI**: Ensure the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md.txt) is
    installed and configured.
2.  **Project Selection**: Set the active Google Cloud project:

    ```bash
    gcloud config set project {project_id}
    ```

3.  **API Enablement**: Ensure BigQuery and BigQuery Reservation APIs are
    enabled:

    ```bash
    gcloud services enable \
        bigquery.googleapis.com bigqueryreservation.googleapis.com
    ```

4.  **Authentication**: Authenticate the environment:
    *   `gcloud` CLI and `bq` command-line tool commands: `gcloud auth login`
    *   SDKs and automation: `gcloud auth application-default login`
    *   Service accounts: Set
        `GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"`

5.  **Cloud Billing & Identity and Access Management (IAM) Roles**:
    *   Verify an active Cloud Billing account is attached to
        `{project_id}`.
    *   Ensure appropriate IAM roles:
        *   `roles/bigquery.jobUser`: Running evaluation queries and
            SQL DDL/DML (pair with read/write roles below to query
            `INFORMATION_SCHEMA`, `--dry_run` rewrites, or run DDL/DML).
        *   `roles/bigquery.metadataViewer`: Inspecting table, storage,
            index, and materialized view metadata (`TABLE_STORAGE`,
            `COLUMNS`, `TABLE_OPTIONS`, `SEARCH_INDEXES`,
            `MATERIALIZED_VIEWS`).
        *   `roles/bigquery.dataViewer`: Dry-running (`--dry_run`) or
            evaluating read-only `SELECT` queries against referenced user
            tables and views (dry-running DML such as `MERGE` also requires
            `roles/bigquery.dataEditor` on the target table).
        *   `roles/bigquery.resourceViewer` or `roles/bigquery.admin`:
            Inspecting project-, folder-, or organization-level jobs
            (`JOBS_BY_PROJECT` for BigQuery BI Engine and workload analysis) at
            the reservations administration project.
        *   `roles/bigquery.dataEditor` or `roles/bigquery.admin`:
            Creating or modifying tables, partitioning, clustering,
            search indexes, and materialized views; dry-running or
            executing DML (`MERGE`, `UPDATE`) against target tables.
        *   `roles/bigquery.dataOwner` or `roles/bigquery.admin`:
            Updating dataset-level properties (`storage_billing_model`,
            dataset Time Travel, and default expiration).
        *   `roles/bigquery.resourceAdmin` or `roles/bigquery.admin`:
            Managing reservations, capacity commitments, and BI Engine
            reservations.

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

## Workflows

Determine the optimization focus of the user's request and follow the relevant
workflow:

    `INFORMATION_SCHEMA` queries, and baseline metric calculations, consult the
    [BigQuery observability skill](../bigquery-observability)
    (`bigquery-observability`). If the `bigquery-observability` companion skill
    is not available in the active environment, all optimization guidelines, DDL
    templates, and decision models across this skill and its reference guides
    are fully self-contained.
-   **Capacity & Editions Modeling:** Evaluate the cost-efficiency of migrating
    workloads from On-Demand to Editions, as well as rightsizing active Edition
    reservations, baseline commitments, and autoscaling caps.
    *   *Instructions:* Read the
        [Capacity Planning and Editions guide](references/capacity_planning_editions.md)
        to provide deep links to BigQuery's built-in recommendation UIs (e.g.,
        Slot Estimator) and guide the user through UI navigation: 1. navigate to
        the Slot Estimator tab, 2. select 'On-Demand' as the source to analyze
        historical query volume, and 3. review the Cost-Optimized
        Recommendations and Slot Usage Chart.
-   **Table & Storage Optimization:** Optimize storage costs from a billing
    model, physical layout, and lifecycle perspective.
    *   *Billing Architecture:* Read the
        [Storage Billing Models guide](references/storage_billing_models.md) for
        guidance on evaluating aggregate compression ratios (e.g. >2:1 threshold
        in US) to recommend Physical vs. Logical billing, noting that the
        break-even ratio depends on specific regional rates and custom
        enterprise contracts. When providing `TABLE_STORAGE` queries, always
        scope with `WHERE table_schema = @dataset_id` (see Safe CLI Execution,
        Identifier Validation & Query Parameters below), use the regional
        dataset view, and warn that 0 rows indicates a region mismatch or lack
        of native tables rather than zero billable usage.
    *   *Partitioning & Clustering Strategy:* Read the
        [Table Partitioning and Clustering guide](references/table_partitioning_clustering.md)
        to generate production DDL templates (CREATE TABLE, CTAS migrations for
        unpartitioned tables, and modifying clustering specifications), enforce
        pruning with `require_partition_filter = true`, and manage partition
        limits (up to 10,000 partitions/table).
    *   *Lifecycle Management:* Read the
        [Storage Lifecycle Management guide](references/storage_lifecycle_management.md)
        to pinpoint inactive data and define precise Time-to-Live (TTL)
        partition expirations, dataset expirations, and Time Travel window
        reductions.
    *   *Acceleration Structures:* Read the
        [Search Indexes guide](references/search_indexes.md) to decide when to
        propose a search index for selective lookups over `STRING` or `JSON`
        data, write the `CREATE SEARCH INDEX` DDL, and tell the user how to
        verify index coverage and usage. Read the
        [Materialized Views guide](references/materialized_views.md) to decide
        when to propose a materialized view for repeated aggregations or joins
        over large base tables, write the `CREATE MATERIALIZED VIEW` DDL, and
        tell the user how to verify that smart tuning uses it. Read the
        [BigQuery BI Engine Acceleration guide](references/bi_engine.md) to
        decide when to propose BI Engine vs. Materialized Views for BI dashboard
        acceleration, diagnose `PARTIAL` or `DISABLED` BI Engine fallback
        reasons (`bi_engine_statistics`), and combine BI Engine with
        materialized views that pre-join or pre-aggregate the data.
-   **SQL Optimization:** Optimize individual SQL queries, including `MERGE`
    statements in incremental loads, to reduce slot-time and the amount of data

> 其余上游内容见 references/overflow.md。
