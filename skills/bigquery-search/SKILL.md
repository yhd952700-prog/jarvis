---
name: bigquery-search
description: "Manages and queries BigQuery AI indexes (CREATE AI INDEX, DROP AI INDEX) for semantic search across one or more text columns. Use when finding BigQuery rows by meaning rather than exact words, checking AI index status, coverage,"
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
  upstream_path: skills/cloud/bigquery-search/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Search

This skill helps you manage BigQuery AI indexes and query AI-indexed tables. An
AI index lets you use the `AI.SEARCH` function to search one or more text
columns of a standard table by meaning without managing models, embedding
columns, or vector indexes. BigQuery builds the index in the background after
you create it and keeps it up to date as the table data changes.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites and environment setup

Before running SQL statements, checking index metadata, or configuring
reservations:

1.  **Google Cloud CLI**: If you run statements from a terminal, verify that the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
    (`gcloud` CLI and `bq` command-line tool) is installed. Ask the user before
    installing tools or modifying the host system; if the `gcloud` CLI or `bq`
    tool is missing, provide the SQL statements directly for the user to run in
    BigQuery Studio (and consult the
    [AI index documentation](https://docs.cloud.google.com/bigquery/docs/ai-index.md)
    if needed).
2.  **Project and location**: Select the active Google Cloud project:

    ```bash
    gcloud config set project {project_id}
    ```

    Replace `{project_id}` with your Google Cloud project ID.

    AI indexes are stored in the same BigQuery dataset location as their base
    table (for example, `us` or `us-central1`). `BACKGROUND` reservations and
    regional `INFORMATION_SCHEMA.JOBS` queries (such as `region-us`) must match
    the table's location. Preview features can have regional availability
    limits; see
    [BigQuery locations](https://docs.cloud.google.com/bigquery/docs/locations.md)
    and [Google Cloud locations](https://cloud.google.com/about/locations).
3.  **Authentication**: Authenticate for the target environment:
    -   `gcloud` CLI and `bq` tool: run `gcloud auth login`
    -   Application SDKs: run `gcloud auth application-default login`
    -   Service accounts: set the `GOOGLE_APPLICATION_CREDENTIALS` environment
        variable to `{path_to_key_file}` (the path to your service account JSON
        key file), for example
        `export GOOGLE_APPLICATION_CREDENTIALS="{path_to_key_file}"`
4.  **API enablement**: Ask the user before enabling APIs, and then enable the
    BigQuery API:

    ```bash
    gcloud services enable bigquery.googleapis.com
    ```

    If you need a `BACKGROUND` reservation for tables with more than 1,000,000
    rows, ask the user before enabling the BigQuery Reservation API:

    ```bash
    gcloud services enable bigqueryreservation.googleapis.com
    ```

5.  **Cloud Billing and Identity and Access Management (IAM) roles**:
    -   Confirm that an active Cloud Billing account is attached to
        `{project_id}` (even where BigQuery offers a free tier, an active
        billing account is required for AI index compute, embedding, and
        storage). Direct the user to
        [BigQuery pricing](https://cloud.google.com/bigquery/pricing) instead of
        hardcoding prices.
    -   Verify the required IAM roles (ask for explicit user approval before
        granting or changing IAM roles):
        -   `roles/bigquery.dataEditor` (or `roles/bigquery.dataOwner`) on the
            table and `roles/bigquery.jobUser` on the project running the query
            job: creating or deleting an AI index (`CREATE AI INDEX` and
            `DROP AI INDEX` statements).
        -   `roles/bigquery.dataViewer` on the table and
            `roles/bigquery.jobUser` on the project running the query job:
            running `AI.SEARCH` queries.
        -   `roles/bigquery.metadataViewer` (also covered by
            `roles/bigquery.dataViewer`) on the table or dataset and
            `roles/bigquery.jobUser` on the project running the query job:
            reading the `INFORMATION_SCHEMA.AI_INDEXES` and
            `INFORMATION_SCHEMA.AI_INDEX_COLUMNS` views.
        -   `roles/bigquery.resourceViewer` on the project and
            `roles/bigquery.jobUser` (or `roles/bigquery.user`) on the project
            running the query job (optional): checking background indexing job
            costs in the `INFORMATION_SCHEMA.JOBS` view.
        -   `roles/bigquery.resourceEditor` on both the reservation
            administration project and the assignee (the table's project, parent
            folder, or organization) (optional): creating a `BACKGROUND`
            reservation and reservation assignment for tables with more than
            1,000,000 rows.

## Workflow

1.  **Check the index before you search.** Query the dataset-qualified
    `INFORMATION_SCHEMA.AI_INDEXES` view for the table. Follow
    [Reading the results](references/ai_index_status.md#reading-the-results) to
    handle missing indexes (including routing to the
    [bigquery-ai-ml](../bigquery-ai-ml) skill if an `AI.EMBED` column or vector
    index already exists), disabled indexes (`disable_time`), `ERROR` state,
    partial coverage, and `NULL` coverage.
2.  **Propose `CREATE AI INDEX`; don't run it without approval.** Background
    indexing processes the table data and adds compute, embedding, and storage
    costs. Show the data definition language (DDL) statement and run it only if
    the user explicitly asks. After creation, recheck the
    `INFORMATION_SCHEMA.AI_INDEXES` view until `coverage_percentage` reaches 100
    before relying on search results. If the user needs a specific embedding
    model or custom vector index options, use an `AI.EMBED` generated column and
    a vector index instead with the [bigquery-ai-ml](../bigquery-ai-ml) skill.
    If the user hasn't chosen columns or the `AUTO COLUMNS` option, inspect the
    table schema to recommend columns to index for the user's task. For column
    options and limits, see the
    [AI index DDL and limits guide](references/ai_index.md).
3.  **Search with two-argument `AI.SEARCH`.** Pass the table (or a pre-filter
    subquery) first and the query string second, and then order by the
    `distance` column (smaller is closer):

    ```sql
    SELECT base.article_id, base.headline, distance
    FROM AI.SEARCH(
      TABLE `{project_id}.{dataset_id}.{table_name}`,
      'renewable energy storage breakthroughs',
      top_k => 15)
    ORDER BY distance;
    ```

    For arguments and pre-filter rules, see the
    [AI.SEARCH guide](references/ai_search.md).

## Rules

-   Use two-argument `AI.SEARCH` (table or pre-filter subquery, then query
    string) on an AI-indexed table so BigQuery searches across all indexed
    columns. Passing the `column_to_search` argument is mainly for tables with
    an `AI.EMBED` generated column (see the [bigquery-ai-ml](../bigquery-ai-ml)
    skill). Although BigQuery accepts a single AI-indexed column, omit the
    `column_to_search` argument on AI-indexed tables.
-   Put structured or numeric filters (such as dates, prices, or categories) in
    a pre-filter subquery's `WHERE` clause and select every indexed column
    (`SELECT *` is simplest). If selective filters return fewer rows than
    expected, increase the `top_k` argument. For allowed clauses, `SELECT`-list
    restrictions, and unsupported joins, aggregation, and views, see
    [Subquery rules](references/ai_search.md#subquery-rules).

> 其余上游内容见 references/overflow.md。
