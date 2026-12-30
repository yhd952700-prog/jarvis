---
name: bigquery-migration-data-exporter
description: "Generates type-safe, schema-aligned database data export SQL files (.sql) for Snowflake, Databricks, Teradata, Oracle, PostgreSQL, and Amazon Redshift directly from BigQuery Migration Service translation_output/metadata configs,"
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
  upstream_path: skills/cloud/bigquery-migration-data-exporter/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Migration Data Exporter

This skill coordinates the generation of type-aware data export SQL scripts
(`.sql` files) for source data warehouses (such as Snowflake, Databricks,
Teradata, Oracle, PostgreSQL, and Amazon Redshift) into target file formats
(such as **BigQuery-aligned Parquet files**), guided by dialect and format
specifications in the **`references/`** directory.

All templates in this skill are **pure SQL generators with zero JDBC or database
connector dependencies**.

> [!TIP]
> Point directly to the BigQuery Migration Service
> **`translation_output/metadata`** directory (local path or Cloud Storage URI).
> It automatically discovers all physical tables and target BigQuery logical
> types from `metadata/config/*.yaml`.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Before you begin

1.  **Google Cloud CLI & Project Setup**: When reading from `gs://` Cloud
    Storage URIs, verify the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md) is installed,
    your project has active Cloud Billing, and set the project:
    `gcloud config set project {project_id}`.
2.  **Enable the API**: When reading from Cloud Storage (`gs://`), ask the user
    before running `gcloud services enable storage.googleapis.com`.
3.  **Authentication & Required IAM Roles**: Authenticate with `gcloud auth
    login` and `gcloud auth application-default login` (or
    `GOOGLE_APPLICATION_CREDENTIALS`). Verify `roles/storage.objectViewer` on
    input metadata buckets (`roles/storage.admin` to create a staging bucket,
    `roles/storage.objectAdmin` to delete staged files).
4.  **Python Environment**: Requires Python 3.9+ with PyYAML only (zero JDBC or
    database driver dependencies). Ask the user before installing packages, then
    install PyYAML in a virtual environment: `pip install pyyaml==6.0.2`.
5.  **Region, Cost & Cleanup**: Ask the user before creating a staging bucket
    (`gcloud storage buckets create gs://{bucket} --location={region}`,
    defaulting to `us-central1` unless your target BigQuery dataset uses another
    region so the bucket stays co-located; see
    [Google Cloud locations](https://cloud.google.com/about/locations) and
    [Google Cloud Pricing](https://cloud.google.com/pricing)). After BigQuery
    ingestion, remove temporary prefixes via
    `gcloud storage rm -r gs://{bucket}/{export_prefix}` only after explicit
    confirmation of the exact URI; deletion is permanent, so never run with an
    empty `{export_prefix}`.
6.  **Snowflake Storage Integration**: Unloading Snowflake directly to a private
    Cloud Storage bucket (`--stage-path 'gcs://...'`) requires a
    [storage integration][snowflake_gcs_integration]; ask the user for its name
    and pass it via `--storage-integration` to emit `STORAGE_INTEGRATION` in
    `COPY INTO` (Snowflake stages such as `@~/bqms_export/` don't need it).

## 1. Direct Consumption of Translation Output Metadata

`bigquery-migration-data-exporter` consumes BigQuery Migration Service
metadata translation output at
`translation_output/metadata/config/<database>/<schema>/<table_name>.yaml`. Each
file specifies `sourceName`, `columns` (source types, precision, scale, and
BigQuery target types), and table vs. view status (configs lacking both
`externalTableName` and `externalTableDdlPath` are views and aren't exported;
Databricks also honors `TableType`).

## 2. Format-Guided Type-Safe Export Fundamentals

A plain unguided `COPY INTO @stage FROM table` or `SELECT *` often fails during
BigQuery ingestion (`bq load`) due to serializer discrepancies (for example,
`VARIANT` JSON encoding, `CHAR(n)` fixed-width space padding, unbounded
Teradata/Oracle/PostgreSQL `NUMBER`/`NUMERIC` scale truncation, PostgreSQL
`MONEY` locale currency formatting, Oracle `DATE` time-of-day components, or
timestamp nanosecond ticks).

To ensure zero type drift and clean BigQuery ingestion, apply type-aware
projections guided by the target format and dialect specifications in the
**`references/`** directory. While Parquet is the standard and recommended
format for BigQuery batch ingestion due to columnar compression and strict
typing, the export structure adapts based on target format requirements.

For Parquet data exports, the core rules are summarized below; the mapping
references listed after them hold the full per-dialect type matrices:

1.  **Session Parameters (Snowflake)**:

    ```sql
    ALTER SESSION SET TIME_OUTPUT_FORMAT = 'HH24:MI:SS.FF6';
    ALTER SESSION SET TIMESTAMP_NTZ_OUTPUT_FORMAT = 'YYYY-MM-DD HH24:MI:SS.FF6';
    ALTER SESSION SET TIMESTAMP_TZ_OUTPUT_FORMAT = 'YYYY-MM-DD HH24:MI:SS.FF6 TZHTZM';
    ```
2.  **Semi-Structured / JSON (`VARIANT`, `OBJECT`, `STRUCT`, `MAP`, `ARRAY`,
    `JSON`, `JSONB`, `SUPER`, `XMLTYPE`, `XML`, `UUID`, `INET`, `GEOMETRY`,
    `GEOGRAPHY`)**:

    *   Snowflake: `TO_VARCHAR(col) AS col`.
    *   Databricks / Spark SQL: `TO_JSON(col) AS col` for `MAP` (and for
        `STRUCT`/`ARRAY` when targeting `JSON` or `STRING`; native passthrough
        `col` when targeting `RECORD`/`ARRAY`); `CAST(col AS STRING) AS col` for
        `VARIANT`/`JSON`/`INTERVAL`.
    *   Teradata: `CAST(col AS CLOB) AS col`.
    *   Oracle: `JSON_SERIALIZE(col RETURNING CLOB) AS col` for 21c+ native
        `JSON`, and `XMLSERIALIZE(CONTENT col AS CLOB) AS col` for `XMLTYPE`.
    *   PostgreSQL: `CAST(col AS TEXT) AS col` for `JSON`, `JSONB`, `XML`,
        `UUID`, `INET`, `CIDR`, `MACADDR`, `INTERVAL`, `BIT`, and `ARRAY`.
    *   Amazon Redshift: `CASE WHEN col IS NULL THEN NULL ELSE
        JSON_SERIALIZE(col) END AS col` for `SUPER` (avoiding bare
        `JSON_SERIALIZE(NULL)` returning `'null'`), `ST_AsText(col) AS col` for
        `GEOMETRY` and `GEOGRAPHY`, `CAST(col AS VARCHAR(64)) AS col` for
        `INTERVALY2M` and `INTERVALD2S`, and uncast `col AS col` for `VARBYTE`
        (`BINARY VARYING`, decoded from `OID 6551` hex strings to binary during
        Parquet streaming) and `HLLSKETCH`.
3.  **Decimals, Numbers, Integers & Floats**:

    *   `NUMBER(p, s)` / `DECIMAL(p, s)` / `NUMERIC(p, s)` with `s > 0` →
        `CAST(col AS DECIMAL(p, s)) AS col` (or `CAST(col AS NUMBER(p, s)) AS
        col` in Oracle, or `CAST(col AS NUMERIC(p, s)) AS col` in PostgreSQL).
    *   Unbounded or unconstrained `NUMBER` / `NUMBER(*)` / `NUMERIC` /
        `DECIMAL` → `CAST(col AS DECIMAL(38, 9)) AS col` in Snowflake, Teradata,
        and Amazon Redshift, `CAST(col AS NUMBER(38, 9)) AS col` in Oracle, or
        `CAST(col AS NUMERIC(38, 9)) AS col` in PostgreSQL (supports `<= 29`
        integer digits and `9` fractional digits by default; override scale in
        Teradata, Oracle, PostgreSQL, and Amazon Redshift by using
        `--unbounded-number-scale`); PostgreSQL `MONEY` → `CAST(col AS
        NUMERIC(38, 2)) AS col`.
    *   `TINYINT` / `BYTEINT` / `SMALLINT` / `INT` / `INTEGER` / `BIGINT` /
        `SERIAL` → `CAST(col AS BIGINT) AS col`. In Oracle, `SMALLINT` →
        `CAST(col AS NUMBER(19, 0)) AS col` and the ANSI `NUMBER(38)` aliases
        `INT` / `INTEGER` → `CAST(col AS NUMBER(38, 0)) AS col`. Scale-0
        decimals with a `TargetType` of `INT64` project as 64-bit integers;
        the mapping references list which `NUMBER(p, 0)` / `DECIMAL(p, 0)`
        precisions become 64-bit integers by default.

> 其余上游内容见 references/overflow.md。
