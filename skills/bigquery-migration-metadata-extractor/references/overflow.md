
JDBC drivers             | Any, including vendor JARs passed with `--driver`        | Only drivers bundled with the extractor; the VM has no vendor JARs and cannot read a local `--driver` path
Credentials              | `@FILE` response file read by the local extractor        | `--password` (read from a file) stored with the other extractor arguments in a Secret Manager secret that the VM reads
Failed extractor tasks   | Partial ZIP still lands in `--output`                    | No ZIP is uploaded; the run fails
Read next                | [local extraction guide](references/local_extraction.md) | [cloud extraction guide](references/cloud_extraction.md)

Pick **local** when any of these is true:

*   The connector needs a JDBC driver that the cloud VM does not have:
    `teradata`, `teradata-logs`, `teradata14-logs`, `oracle`, `oracle-logs`,
    `oracle-stats`, `sqlserver`, `mysql`, `netezza`, `vertica`, `vertica-logs`.
    Locally, the `bqms` launcher downloads the Oracle, SQL Server, and MySQL
    drivers itself (the local extractor ships without JDBC drivers, so the
    launcher also downloads the Snowflake, Redshift, PostgreSQL, and Greenplum
    drivers); Teradata, Netezza, and Vertica need `--driver` (Section 3).
*   The database is only reachable from the user's network (on-prem, VPN,
    private endpoint with no route from Google Cloud).
*   The user cannot create Compute Engine VMs, service accounts, or secrets in
    the project.
*   `--host` is `localhost`, `127.0.0.1`, `::1`, or a private address with no
    route from a Google Cloud VPC. Never use `--run-mode=cloud` for these; the
    VM cannot reach them (on the VM, `127.0.0.1` is the VM itself, even if the
    user says the address is routed). Ask for a routable address, or, if the
    user already accepted a fallback, run locally with the same `--output` and
    drop the cloud-only flags.

Pick **cloud** when the database is reachable from Google Cloud (Snowflake,
Redshift, BigQuery, cloud-hosted PostgreSQL/Greenplum, Hive metastore) and the
user wants nothing installed locally. Always tell the user which run mode you
chose and why (for example, vendor JDBC driver or network reachability limits).

## 2. Connectors and Commands

Each connector extracts **either** catalog metadata **or** query logs, so it
belongs to exactly one command. Run both commands to get both.

Source                | `metadata extract` connector                                                                          | `query-logs extract` connector
:-------------------- | :---------------------------------------------------------------------------------------------------- | :-----------------------------
Snowflake             | `snowflake` (or `snowflake-account-usage-metadata`, `snowflake-information-schema-metadata`)          | `snowflake-logs` (or `snowflake-account-usage-logs`, `snowflake-information-schema-logs`)
Amazon Redshift       | `redshift`                                                                                            | `redshift-raw-logs` (or `redshift-logs`, `redshift-serverless-logs`)
Teradata              | `teradata`                                                                                            | `teradata-logs` (version 15+), `teradata14-logs`
Oracle                | `oracle` (DDL), `oracle-stats` (workload statistics for assessment; window set by `--query-log-days`) | `oracle-logs`
Google BigQuery       | `bigquery`                                                                                            | `bigquery-logs`
Greenplum             | `greenplum`                                                                                           | `greenplum-logs`
Vertica               | `vertica`                                                                                             | `vertica-logs`
PostgreSQL            | `postgresql`                                                                                          | none
SQL Server / Azure    | `sqlserver`                                                                                           | none
MySQL                 | `mysql`                                                                                               | none
Netezza               | `netezza`                                                                                             | none
Apache Hive metastore | `hiveql`                                                                                              | none

> [!TIP]
> Catalog metadata is fast (minutes) and is all that SQL translation,
> schema creation, Parquet export, and static lineage need. Query logs take
> longer and are only needed for workload assessment or lineage of queries that
> are not stored as views (for example dbt or Airflow `INSERT ... SELECT` jobs).
> Always bound log extraction with `--query-log-start`/`--query-log-end` or
> `--query-log-days` (after `--`).

## 3. Flags

gcloud flags (before `--`):

Flag                                          | Run mode   | Meaning
:-------------------------------------------- | :--------- | :------
`--connector`                                 | both       | Required. Must match the command (Section 2).
`--output`                                    | both       | Required. `gs://BUCKET/PATH/` (or a `.zip` object path). Local mode also accepts a local file or directory path.
`--run-mode`                                  | both       | `local` (default) or `cloud`.
`--expected-owner`                            | both       | Project that must own the `--output` bucket (defaults to the current project).
`--endpoint-mode`                             | both       | Standard gcloud regional endpoint selection; leave unset unless the user asks.
`--project`                                   | both       | Standard gcloud project flag.
`--zone`, `--secret`, `--network`, and others | cloud only | See the [cloud extraction guide](references/cloud_extraction.md).

Extractor flags (after `--`):

Flag                                                       | Meaning
:--------------------------------------------------------- | :------
`--host`, `--port`, `--url`                                | Server address, or a full JDBC URL that overrides host and port.
`--user`, `@FILE`                                          | User, and a response file holding the password (Section 4).
`--database`, `--schema`                                   | Comma-separated lists to limit what is extracted. `postgresql` and `redshift` extract only a single `--database` and ignore `--schema`; run once per database, each with its own `--output`.
`--warehouse`, `--role`                                    | Snowflake session settings (set per session; never change user defaults).
`--assessment`                                             | Extra data for BigQuery Migration Assessment (omit `--database` and `--schema` with `snowflake`). On Amazon Redshift Serverless, omit `--assessment` for catalog-only extraction or run locally because provisioned-only `stv_*` views fail with permission denied (see [cloud](references/cloud_extraction.md) and [local](references/local_extraction.md) guides). Only affects `teradata`, `teradata-logs`, `redshift`, `redshift-raw-logs`, `snowflake`, `snowflake-logs`, `hiveql`, and `greenplum-logs`.
`--query-log-start`, `--query-log-end`, `--query-log-days` | Query log window for `*-logs` connectors.
`--driver`                                                 | Vendor JDBC driver JAR(s) (required for `teradata*`, `vertica*`, and `netezza`; optional override when the local `bqms` launcher downloads the driver). Local mode only.

## 4. Credentials

Never type a literal password on the command line or ask the user to paste it
into chat. Ask the user to run the command below in their own terminal with
`DB_PASSWORD` set (for example, `read -rs DB_PASSWORD && export DB_PASSWORD`),
or create the file another way, and share only its path. Both commands error if
`DB_PASSWORD` is unset.

**Local mode: `@FILE` response file.** The local extractor reads `@FILE`
arguments as YAML response files and turns each key into a flag, so a file with
`password: ...` supplies `--password` without putting it on the command line.
Write it so only the user can read it, with the value single-quoted (any `'`
doubled) so special characters survive. This form works in `bash`, `zsh`, and
`sh` and assumes a single-line password:

```bash
: "${DB_PASSWORD:?DB_PASSWORD is not set}" && umask 077 && printf "password: '%s'\n" "$(printf '%s' "$DB_PASSWORD" | sed "s/'/''/g")" > ./extractor-secret.yaml
```

Pass `@./extractor-secret.yaml` after `--` (for a file outside the current
directory use an absolute path such as `@$HOME/path/file.yaml`; `@~/...` is not
expanded).

**Cloud mode: `--password` read from a file.** The CLI stores the extractor
arguments in Secret Manager exactly as given, and the VM runs the extractor with
them. The VM has none of your local files, so an `@FILE` argument fails there.
Put the password in a file only the user can read and pass it with command
substitution after `--`:

```bash
: "${DB_PASSWORD:?DB_PASSWORD is not set}" && umask 077 && printf '%s' "${DB_PASSWORD}" > ./db_password
```

```text
-- ... --password="$(cat ./db_password)"
```

The value then lives in the run's Secret Manager secret (delete it after the
run, Section 5) and is visible in this machine's process list while gcloud runs,
so use a machine only the user can access.

Delete the password file when done if you created it; leave a file the user
supplied in place.

## 5. Quick Start

Local (Teradata on-prem with the vendor driver):

```bash
gcloud alpha bq migration metadata extract \
    --connector=teradata \
    --output="gs://{bucket}/teradata_metadata/" \
    -- \
    --host="{teradata_host}" \
    --user="{db_user}" \
    --driver="{path_to}/terajdbc4.jar" \
    --assessment \
    @./extractor-secret.yaml
```

Cloud (Snowflake through the Cloud Extractor):

```bash
gcloud alpha bq migration metadata extract \
    --connector=snowflake \
    --output="gs://{bucket}/snowflake_metadata/{run_label}/" \
    --run-mode=cloud \
    --project="{project_id}" \
    --zone="{zone}" \
    --secret="bqms-extractor-creds-{run_label}" \
    -- \
    --host="{account_identifier}.snowflakecomputing.com" \
    --user="{db_user}" \
    --database="{db_name}" \
    --warehouse="{db_warehouse}" \
    --role="{db_role}" \
    --password="$(cat ./db_password)"
```

`--secret` is optional. Without it the CLI creates
`bqms-extractor-creds-run-EPOCH_SECONDS`, prints its name, and labels it
`goog-bqms-extractor-run-id`. If you pass `--secret`, use a new `{run_label}`
for every run: for a secret that already exists the CLI only adds a version,
and deleting that secret later would also delete its earlier versions.

Give every cloud run an `--output` prefix that holds no `.zip` yet, such as a
new `{run_label}` folder. gcloud reports success as soon as it finds any
non-empty `.zip` under `--output`, without checking when it was written. An
older archive there (from an earlier metadata, query-log, or local run) ends
the command at once with `Extraction complete` while the new VM is still
starting, and deleting the secret then breaks the real run. If the user names a
prefix, use it as given after checking that `gcloud storage ls
"gs://{bucket}/{path}/"` lists no `.zip`; otherwise propose a new sub-prefix.

Every answer that runs or recommends an extraction must include these steps, in
order, with their commands:

1.  Check the exit code and task summary (Section 6, step 1).
2.  Verify the output with the statistics template (Section 6, step 2): `cp
    <SKILL_DIR>/assets/extraction_stats_template.py ./extraction_stats.py &&
    python3 ./extraction_stats.py --input "gs://{bucket}/{path}/"`.
3.  After a cloud run, delete the run's Secret Manager secret once steps 1 and 2
    are done (or right away if the run failed), and say why: it still holds the
    database password. Delete the `--secret` name if you passed one: `gcloud
    secrets delete bqms-extractor-creds-{run_label} --project={project_id}
    --quiet`. Otherwise delete the auto-named
    `bqms-extractor-creds-run-EPOCH_SECONDS` secret the command printed, or find
    it with `gcloud secrets list
    --filter="labels.goog-bqms-extractor-run-id:*"`. Only delete secrets created
    for this run; if the user had you reuse an existing secret, record its
    newest version before the run and destroy only a version this run added.
    See the cleanup section of the
    [cloud extraction guide](references/cloud_extraction.md).
4.  Delete `extractor-secret.yaml` or `db_password` if you created it; leave a
    file the user supplied in place.

## 6. Check the Result

1.  **Exit code and task summary.** The extractor exits 1 when any required task
    fails. What that means depends on the run mode:

    *   **Local:** gcloud reports `BigQuery Migration Extractor failed with exit
        code 1`, but the extractor has already written the ZIP to `--output`,
        with a `*.exception.txt` entry for each failure. A ZIP present after
        this error is a partial success, not a reason to rerun.
    *   **Cloud:** the VM uploads the ZIP only when the extractor exits 0, so
        `Extraction complete` means success only if `--output` held no `.zip`
        before the run (Section 5). If any required task fails, nothing is
        uploaded and gcloud reports `Extraction finished, but no non-empty
        artifact was found`. Always tell the user both next steps: read the
        VM's logs to see why the extractor failed, and then either fix the
        cause and rerun, or rerun with `--run-mode=local`, which keeps the
        partial ZIP. gcloud prints a `gcloud logging read
        'resource.type="gce_instance" AND resource.labels.instance_id="..."'`
        command only when it finds error entries; otherwise query the logs by
        the VM name from the `Instance Link:` line (see Monitoring in the
        [cloud extraction guide](references/cloud_extraction.md)). Also delete
        the run's secret (Section 5).

    For a local partial ZIP, read the `N TASKS SUCCEEDED / N TASKS FAILED`
    summary and failed entries (`unzip -l {archive}.zip '*.exception.txt'`, then
    `unzip -p {archive}.zip '{task}.exception.txt' | grep -m 3 -E
    '^\s*message:'`). A failure is harmless when a version-specific fallback
    succeeded (for example, `functions.csv.exception.txt` next to
    `functions-11.csv` on PostgreSQL 11+).
2.  **Archive integrity and statistics.** Copy the
    [extraction statistics template][extraction_stats_template]
    (`<SKILL_DIR>/assets/extraction_stats_template.py`, where `<SKILL_DIR>` is
    this skill's directory) into the working directory and run it on the ZIP,
    its folder, or the Cloud Storage prefix:

    ```bash
    cp <SKILL_DIR>/assets/extraction_stats_template.py ./extraction_stats.py
    python3 ./extraction_stats.py --input "gs://{bucket}/snowflake_metadata/"
    ```

    If the `gs://` form fails, copy the ZIP locally with `gcloud storage cp` and
    run the script on the local file.

    It rejects incomplete archives (22-byte placeholders) and reports the
    views, and columns, total base table row counts and byte sizes, per-schema
    and per-table breakdowns, and the column data type distribution. See the
    [statistics report specification](references/extraction_stats_report.md)
    for the full report metrics and the `# CUSTOMIZE:` extension points (for
    example, editing `_EXCLUDED_SYSTEM_SCHEMAS` or `_should_include_schema()` to
    drop a `STAGING_TMP` schema).

> [!NOTE]
> The script computes object, row, and byte counts from Snowflake, Redshift
> (`svv_*`), and Teradata (`dbc.*V`) layouts, and table/view/top-level column
> counts from BigQuery `tables.jsonl` (rows and sizes show `N/A`). It reads run
> (PostgreSQL, Oracle, Hive `tables.jsonl`), it still validates the archive and
> reports connector/host, while object counts stay zero and status can show
> `UNKNOWN` (or `FAILURE` on PostgreSQL 11+ due to harmless `functions.csv` /
> `aggregates.csv` fallbacks); use the extract task summary and Section 7 files.

## 7. Output Archives

Unless `--output` names a `.zip` object, the extractor names the ZIP
`dwh-migration-{connector}-metadata.zip` for `metadata extract` connectors and
`dwh-migration-{connector}.zip` for `query-logs extract` connectors, whose names
already end in `-logs`: `snowflake` writes
`dwh-migration-snowflake-metadata.zip` and `snowflake-logs` writes
`dwh-migration-snowflake-logs.zip`. A few names differ (`oracle-stats` writes
`dwh-migration-oracle-stats.zip`; `hiveql`, and query logs extracted with
`--assessment`, add a `-YYYYMMDDTHHMMSS` timestamp), so list `--output` to find
the archive. Every archive contains `compilerworks-metadata.yaml` (extractor
version and arguments) plus connector-specific CSVs:

```text
dwh-migration-snowflake-metadata.zip
├── databases-au.csv, schemata-au.csv, tables-au.csv, columns-au.csv
├── views-au.csv, functions-au.csv, external_tables.csv

dwh-migration-snowflake-logs.zip
├── query_history_2026-08-05T000000Z.csv   # One file per rotation window
└── compilerworks-metadata.yaml

dwh-migration-postgresql-metadata.zip
├── database.csv, is_columns_private.csv, pg_views_private.csv
├── functions-11.csv, aggregates-11.csv, types.csv, casts.csv
├── is_columns_generic.csv, pg_views_generic.csv, pg_user.csv
├── *.csv.exception.txt
└── compilerworks-{metadata.yaml,arguments.txt,version.txt,format.txt}
```

In PostgreSQL archives, `*_private.csv` holds user objects
(`is_columns_private.csv` includes view columns; subtract `pg_views_private.csv`
to count base tables) and `*_generic.csv` holds system objects.
`functions-11.csv`, `aggregates-11.csv`, and `types.csv` only list objects on
`search_path` (`"$user", public`); to include other schemas, replace
`--host`/`--port`/`--database` with
`--url="jdbc:postgresql://{host}:{port}/{db_name}?currentSchema={schema1},{schema2},public"`.

Archives never store the database password (verify `compilerworks-arguments.txt`
and `compilerworks-metadata.yaml` have no `password` entry), but they contain
on the same machine). Keep archives in a private bucket.

## 8. Downstream BigQuery Workflows

Each cloud run writes to its own `--output` prefix (Section 5). To combine
finished ZIPs into a shared prefix, copy them with `gcloud storage cp
"gs://{bucket}/{run_prefix}/*.zip" "gs://{bucket}/assessment/"` (never use a
shared prefix as a cloud `--output`). Then:

1.  **BigQuery Migration Assessment**: direct the user to **BigQuery >
    Migration > Assessment** in the Google Cloud console with the Cloud Storage
    prefix holding metadata (`--assessment`) and logs.
2.  **Batch SQL translation**: attach the metadata ZIP as schema context in
    **BigQuery > Migration > SQL translation**, or via the BigQuery Migration
    API / BigQuery Migration Service MCP tools (see
    `bigquery-migration-sql-translator`).
3.  **Table data transfer (out of scope)**: this skill extracts catalog metadata
    and query logs only. For table rows (such as Snowflake `COPY INTO` unloads),
    ask whether they want the [BigQuery Data Transfer Service][bq_dts]
    (including the [Snowflake transfer connector][snowflake_dts]) or exporting
    to Parquet/CSV in Cloud Storage and loading with `bq load`.

[bq_dts]: https://docs.cloud.google.com/bigquery/docs/dts-introduction.md
[cloud_locations]: https://cloud.google.com/about/locations
[extraction_stats_template]: assets/extraction_stats_template.py
[gcloud_install]: https://cloud.google.com/sdk/docs/install
[snowflake_dts]: https://docs.cloud.google.com/bigquery/docs/migration/snowflake-transfer.md
