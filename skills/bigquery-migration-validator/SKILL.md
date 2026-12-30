---
name: bigquery-migration-validator
description: "Validates that tables migrated to BigQuery match their source (Teradata, Snowflake, Oracle, Redshift, Databricks, PostgreSQL, SQL Server, MySQL, MariaDB, Hive, Impala, Vertica) with the BigQuery Migration Service"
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
  upstream_path: skills/cloud/bigquery-migration-validator/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Migration Validator

The validation tool compares a source table with its migrated BigQuery table. It
runs in two halves:

1.  **Client (this machine)**: Reads the config, queries the source database,
    and stages a row sample, source aggregates, and run metadata in Cloud
    Storage. It then starts a BigQuery Migration Service workflow for each table
    and exits.
2.  **Backend (Google Cloud, asynchronous)**: Loads the staged sample into
    BigQuery, compares it with the target table, and writes the results to
    BigQuery and Cloud Storage.

Results do not exist when the command exits. Wait for the workflow to finish
before reading them (Section 4).

## Usage attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Before you begin

1.  **Google Cloud CLI and project**: Ensure the
    [Google Cloud CLI][gcloud_install] is installed, verify that the Google
    Cloud project has an active Cloud Billing account, and configure the target
    project (check regional service availability at
    [Google Cloud locations][cloud_locations] when choosing `--location` for
    validation workflows):

    ```bash
    gcloud config set project PROJECT_ID
    ```

2.  **Enable the APIs** (ask the user before enabling APIs): BigQuery
    (`bigquery.googleapis.com`), BigQuery Migration
    (`bigquerymigration.googleapis.com`), Cloud Storage
    (`storage.googleapis.com`), and Secret Manager
    (`secretmanager.googleapis.com`, when reading source passwords from Secret
    Manager):

    ```bash
    gcloud services enable \
        bigquery.googleapis.com \
        bigquerymigration.googleapis.com \
        storage.googleapis.com
    # Only when source passwords come from Secret Manager:
    gcloud services enable secretmanager.googleapis.com
    ```

3.  **Local runtime, authentication, and Identity and Access Management (IAM)
    permissions** (ask before installing software):

    *   **Runtime and drivers**: Java 11 or later (JRE 11+) first on `PATH`, the
        `bqms` gcloud CLI component (installed on first use or with
        `gcloud components install bqms`), local network access to the source
        database, and user-supplied JDBC driver JARs for Teradata
        (`terajdbc4.jar`), Apache Hive (`hive-jdbc.jar`), Vertica
        (`vertica-jdbc.jar`), Impala, and DuckDB in `./drivers` or
        `BQMS_DRIVER_DIR` when required (other JDBC drivers download on first
        use; see [connections and drivers](references/connections.md)).
    *   **Google Cloud credentials and IAM**: Authenticate the Google Cloud CLI
        and Application Default Credentials with `gcloud auth login` and
        `gcloud auth application-default login` (or set
        `GOOGLE_APPLICATION_CREDENTIALS` for a service account). The identity
        needs write access to the staging Cloud Storage bucket
        (`roles/storage.objectAdmin`), permission to create BigQuery Migration
        Service workflows (`roles/bigquerymigration.editor`), and permission to
        run BigQuery jobs and write validation results in the target project
        and, if set, the `results.projectId` project
        (`roles/bigquery.dataEditor` and `roles/bigquery.jobUser`). With Secret
        Manager passwords, it also needs `roles/secretmanager.secretAccessor` on
        the secret, or `roles/iam.serviceAccountTokenCreator` on the service
        account named in `secretImpersonateServiceAccount` (which then needs the
        accessor role).

4.  **Cost and cleanup**: Review
    [Google Cloud Pricing](https://cloud.google.com/pricing) for BigQuery, Cloud
    Storage, and Secret Manager. Staged samples in Cloud Storage contain source
    rows. When validation is complete, ask the user before deleting the staged
    run directory (a `gcs_paths` entry in `run_state.json`) and any per-run
    tables they no longer need (list them as in the
    [results reference](references/results.md), Section 5). Deleting the run
    directory also deletes the backend reports stored there (`results.json`,
    `validation_summary.txt`, `column_details.txt`, `queries.sql`) and
    `sample_metadata.json`, so `run_history.gcs_uri` no longer resolves;
    say so and offer to copy the reports locally first:

    ```bash
    gcloud storage cp CLOUD_STORAGE_RUN_PATH/results.json \
        CLOUD_STORAGE_RUN_PATH/validation_summary.txt \
        CLOUD_STORAGE_RUN_PATH/column_details.txt \
        CLOUD_STORAGE_RUN_PATH/queries.sql LOCAL_DIR/
    gcloud storage rm --recursive CLOUD_STORAGE_RUN_PATH
    bq rm -f -t RESULTS_PROJECT:DATASET.TABLE_NAME
    ```

## 1. What gets compared

Pillar        | `--validation-types` | Compares                                                                                                                    | Coverage
:------------ | :------------------- | :-------------------------------------------------------------------------------------------------------------------------- | :-------
**Schema**    | `schema`             | Column presence, mapping, and data type compatibility (one of 9 compatibility notes)                                        | All columns
**Aggregate** | `aggregate`          | Column statistics per type (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `SUM_LENGTH`, ...), computed per partition, then rolled up | 100% of rows (pushed down)
**Data**      | `data`               | Cell-by-cell values joined on comparison keys, with a distance per mismatched cell                                          | Sampled or full rows

With `--validation-types` omitted, all three run. With `--validation-types` set
(for example `--validation-types=schema,aggregate`), only the listed types run.
Query (code) validation is not available in this tool.

Each pillar catches what the others miss. Aggregates cover every row cheaply but
cannot see offsetting errors (one row +5, another -5). Row sampling sees those
but only in the sample. Run both for sign-off.

## 2. Quick start

Both validation commands run in the **alpha** release track through the Google
Cloud CLI, which calls the `bqms` component (Java 11+ required). Arguments after
`--` are forwarded unchanged to the validation client.

> [!IMPORTANT]
> The commands are in the alpha track. If the gcloud CLI reports an invalid
> choice or unknown command, ask the user before running `gcloud components
> update` (or `gcloud components install alpha bqms`). If the Google Cloud CLI
> was installed with a system package manager such as `apt` or `yum`, the
> component manager is disabled; have the user upgrade `google-cloud-cli`
> through that package manager instead. If the command is still unavailable,
> stop and point the user to the [CLI reference](references/cli.md) and the
> [installation guide][gcloud_install] rather than retrying.

```bash
# 1. Generate per-table configs offline from extractor metadata or BigQuery
#    Migration Service translation output (writes ./validation_config/).
gcloud alpha bq migration validation configure \
    --metadata=dwh-migration-oracle-metadata.zip \
    --target-dataset=warehouse \
    --output=validation_config

# 2. Edit validation_config/connections.yaml (check the source dialect;
#    set the target dataset) and settings.yaml (googleCloudStorage.gcsPath),
#    then run schema and aggregate checks first.
gcloud alpha bq migration validation run validation_config/ \

> 其余上游内容见 references/overflow.md。
