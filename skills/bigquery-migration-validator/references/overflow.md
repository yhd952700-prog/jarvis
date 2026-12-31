
    --location=us --validation-types=schema,aggregate

# 3. Run row-level comparison, optionally on a subset of tables.
gcloud alpha bq migration validation run validation_config/ \
    --location=us --validation-types=data --tables=orders
```

Then wait for the workflows (Section 4) and investigate (Section 5).

Every answer that runs or recommends `validation run` must tell the user that
the comparison finishes later in a BigQuery Migration Service workflow, that
exit code 0 does not mean the data matched, and how to check the workflow before
reading results. Users who skip this read an empty or stale results dataset as a
pass.

## 3. Configure

Settings come from YAML (modular `validation_config/` directory or one
`validation-config.yaml`), then CLI flags. The essentials:

*   `connections`: a `source` and a BigQuery `target`. The target needs
    `projectId` and `dataset`; without `dataset` the run fails, even when every
    `targetTable.name` is fully qualified. `configure` can scaffold the wrong
    source `dialect` (for example `snowflake` for PostgreSQL metadata), so
    check it and its properties before the first run. Connection names are
    letters and digits only; a name with `_` or `-` fails config validation. If
    the user asks for such a name, drop the separators (for example `sales-db`
    becomes `salesdb`) and tell them why, because the name also forms the
    environment variable prefix. Keep secrets out of YAML: use
    `BQMS_VALIDATION_<CONNECTION>_PASSWORD` or a Secret Manager reference (see
    [connections and drivers](references/connections.md)). Never ask the user
    to type a password into the conversation and never echo one. For commands
    you run yourself, use a Secret Manager reference (`passwordSecret` or
    `BQMS_VALIDATION_<CONNECTION>_PASSWORD_SECRET`); give plaintext `export`
    lines only for the user to run in their own terminal.
*   `googleCloudStorage.gcsPath`: required staging bucket (`gs://bucket/path`,
    no trailing slash). Results artifacts also land here.
*   Per table: `sourceTable` and `targetTable` (each with `name` and, under
    `sourceTable`, `comparisonKeys`: the columns that uniquely identify a row
    for the validation join when the table has no primary key — explain that
    `comparisonKeys` only control how validation matches rows, so no database
    primary key or schema change is needed; `configure` fills them in only
    when the metadata includes primary keys), `columnSettings` (exclusions,
    transforms, tolerances), `sampleSize`, and `partitioning`.
*   `results.dataset` and optional `results.projectId`: BigQuery dataset and
    project for results (defaults `validation_results` and the target
    connection's project). Query results where these point.

Details: [configuration reference](references/configuration.md).

## 4. Run and wait

1.  Run `gcloud alpha bq migration validation run`. Exit code 1 means a config
    or source-side failure; read the error and fix it. Exit code 0 means the
    samples were staged (or that usage was printed for a bad forwarded flag;
    check the output). Mismatches never change the exit code.
2.  Confirm a workflow started. The client prints a workflow name per table and
    writes `run_state.json` (run ID, Cloud Storage paths, workflow names,
    results dataset) to `--output-dir` (default `/tmp/validation_outputs`,
    passed after `--`). If it instead prints "Could not initiate BigQuery
    Migration Service validation workflow", fix the cause it reports (usually
    permissions or the API not enabled) and re-run, or create the workflow from
    the Google Cloud console link it prints.
3.  Poll until the workflow finishes:

    ```bash
    gcloud bq migration-workflows describe WORKFLOW_NAME
    ```

    Or check `run_history.status` in the results dataset; `IN_PROGRESS` means
    the backend is still working.

## 5. Investigate results

Results are in three places. Pick by question, not by habit:

Surface                                        | Audience       | Grain                                          | Use for
:--------------------------------------------- | :------------- | :--------------------------------------------- | :------
BigQuery results dataset                       | Agents, humans | Run, slice (partition), column, aggregate, row | All investigation; the only source for per-partition and per-row detail
Cloud Storage `results.json`                   | Agents         | One run (whole table)                          | Quick status of one table without BigQuery access; execution times
`validation_summary.txt`, `column_details.txt` | Humans         | One run                                        | Show the user; do not parse
Web UI                                         | Humans         | All of the above, visual                       | Point the user to it if the printed link is a real URL

Investigate by zooming in one level at a time, stopping as soon as the cause is
clear:

1.  **All tables**: Latest run per table with status, row deltas, and mismatch
    counts. Errors first, then the largest mismatch counts.
2.  **One table, by pillar**: Schema compatibility, then failed aggregates, then
    missing rows, then per-column mismatch statistics.
3.  **Partitions**: Per-slice metrics show whether mismatches are local (one day
    or range: a failed load) or everywhere (a systematic conversion).
4.  **Rows**: Group mismatched cells by column and distance, then read a few
    rows to confirm the pattern.
5.  **Fix and re-run narrowly**: Pass `--tables` and `-- --where`, then compare
    the new run with the old one.

Then zoom back out: say which tables pass, which have explained differences, and
which need a fix in the migration itself. A narrower re-run (some
`--validation-types`, or `--where`) becomes the table's latest run without
covering the rest; a table passes only when every pillar and the whole table
passed.

Queries, field names, and decision rules for each level:
[investigation workflow](references/investigation.md). What every status, field,
and table means: [results reference](references/results.md).

## 6. Reference guides

Guide                                                         | Read when
:------------------------------------------------------------ | :--------
[CLI reference](references/cli.md)                            | Installing, running, flags, exit codes, workflow status
[Configuration reference](references/configuration.md)        | Writing or auditing YAML, keys, transforms, tolerances
[Connections and drivers](references/connections.md)          | Credentials, Secret Manager, JDBC drivers, JDBC URLs
[Sampling and partitioning](references/performance_tuning.md) | Sample sizes, partitioned runs, wide tables, concurrency
[Results reference](references/results.md)                    | Statuses, `results.json`, BigQuery tables and views, distances
[Investigation workflow](references/investigation.md)         | Step-by-step drill-down queries and decision rules
[Dialects and types](references/dialect_mapping.md)           | Default aggregates, type compatibility, dialect quirks
[Troubleshooting](references/troubleshooting.md)              | Mismatch signatures and their config fixes, run errors

For general product overview, standard status tables, and Cloud Storage report
descriptions, see the
[BigQuery migration validation documentation][validation_docs].

## 7. Operating principles

1.  **Read-only**: Validation only runs `SELECT` on the source and target. Never
    modify source or target data to make a validation pass.
2.  **Mismatches are findings, not failures**: A run that finishes with
    mismatches (`COMPLETED_WITH_MISMATCHES`) succeeded and found differences.
    Reserve "failed" for `ERROR` runs and non-zero exit codes.
3.  **Explain before excluding**: Do not add `exclude`, tolerances, or
    transforms to hide a difference until the row-level evidence shows it is a
    representation difference (padding, precision, empty string versus NULL) and
    not lost or wrong data. Say which one it is.
4.  **Protect row data**: Mismatch tables hold real customer values. Query
    aggregates and small samples (`LIMIT`), and do not paste bulk row values
    into the conversation unless the user asks.
5.  **Edit the user's config in place**: When the user names a config file, read
    it, change only what the task needs, and keep everything else as written:
    table names (including dataset or schema prefixes), `comparisonKeys`,
    filters, and settings. Do not normalize or shorten existing names. A changed
    `targetTable.name` points the comparison at a different table, and a dropped
    `comparisonKeys` changes what counts as a missing row, so either silently
    changes what is validated. If something existing looks wrong, say so instead
    of changing it.

[cloud_locations]: https://cloud.google.com/about/locations
[gcloud_install]: https://docs.cloud.google.com/sdk/docs/install-sdk.md
[validation_docs]: https://docs.cloud.google.com/bigquery/docs/migration/migration-validation.md
