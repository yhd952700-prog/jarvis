
    output, so check the translation as in step 3 rather than relying on it.

## 2. Batch Translation Workflow

Batch translation handles multiple files staged in Cloud Storage. It resolves
cross-file dependencies and produces a consolidated translation summary report
(`translation_report.csv`).

### Steps

1.  **Stage Input Files to Cloud Storage**: Upload the raw SQL files,
    configuration files (`*.config.yaml`), and any metadata file from the local
    workspace to a Cloud Storage input folder:

    ```bash
    gcloud storage cp input/*.sql gs://my-bucket/migration/input/
    gcloud storage cp *.config.yaml gs://my-bucket/migration/input/
    ```

    *Note: Do not pass configuration file paths in tool parameters if those
    files are already located inside `sourceBaseUri`.*

    Use new, empty Cloud Storage input and output folders for each run (e.g.
    with a timestamp suffix). Stage only files from the local workspace or
    generated in this run. Never reuse or copy inputs, DDL, or outputs that are
    already in a bucket from earlier runs: they may come from different inputs
    or settings.

2.  **Initiate Batch Translation**:

    -   **Translating SQL Queries (`translate_batch_queries`)**: Call
        `translate_batch_queries` with `projectNumber`, `location`,
        `sourceDialect`, `targetDialect`, `sourceBaseUri`, and `targetBaseUri`.
    -   **Translating Metadata Zip Files (`translate_metadata`)**: To aid batch
        translation by generating target BigQuery DDL schema definitions from an
        extracted database metadata zip file (`metadata.zip` from Teradata,
        Oracle, etc.), call `translate_metadata` specifying `metadataFileUri`
        (Cloud Storage URI to `metadata.zip`) and `targetBaseUri` (destination
        Cloud Storage folder).

3.  **Poll Completion (`fetch_batch_translation`)**: Poll using the returned
    workflow ID until `translation.state` is `SUCCEEDED` or `FAILED`, at the
    interval given in the BigQuery Migration Service MCP tool
    descriptions.

4.  **Retrieve & Inspect Outputs**: Download the generated files from
    `translation.target_base_uri`:

    ```bash
    gcloud storage cp -r gs://my-bucket/migration/output/ ./local_output/
    ```

    Locate and inspect `report/translation_report.csv` to review all warnings,
    errors, and line-level diagnostics. Then scan the generated `.sql` files for
    `ERROR_TYPE(...)` and inline error comments, which the report can miss, and
    dry-run the generated SQL when a BigQuery project is available (handle `Not
    found` errors as in the interactive workflow). Check the output for the
    patterns in the source dialect's gotchas reference, if one exists. Resolve
    or clearly report every remaining issue; do not describe the output as clean
    until this check passes.

5.  **Iterate Until Clean**: Resolve the issues found in step 4 as described in
    [Resolving Translation Issues](#resolving-translation-issues), and re-run
    from step 1 with the changed inputs.

6.  **Post-processing (Final Step Only)**: Only after resolving every compiler
    error that re-translation can fix, execute any application-level
    post-processing (e.g. AST re-injection) to restore host source files.
    [effect_correctness.md](references/effect_correctness.md) lists the errors
    that may remain when re-injecting embedded SQL.

## Resolving Translation Issues

Both workflows resolve issues the same way:

-   Identify the **Effect** (`CORRECTNESS`, `COMPLETENESS`, `COMPATIBILITY`) of
    each issue, and resolve them in order of compiler phase dependencies:
    `CORRECTNESS` (parse errors) first, then `COMPLETENESS` (missing objects),
    then `COMPATIBILITY` (unsupported features).
-   **MUST Read the Reference Guide** for each effect in
    [Troubleshooting by Error Effect](#troubleshooting-by-error-effect) BEFORE
    applying fixes, and follow its resolution workflow.
-   Fixes can preprocess the input (e.g. prepend DDL) or post-process the
    BigQuery Migration Service output (e.g. a rewrite that a dialect gotcha
    calls for). Run BigQuery Migration Service on the preprocessed input rather
    than translating it yourself.
-   Keep the source system's dialect for every re-translation. Another dialect
    may accept the same SQL but translate it with different semantics (e.g.
    return types, numeric types, or identifier case), so don't switch dialects
    to get cleaner output.
-   Rewrites of the BigQuery Migration Service output, including
    optimizations the user asks for, must return the same rows as the source
    query. For example, a filter that runs after a row limit (`TOP`, `LIMIT`)
    can't be merged into the query before the limit.
-   Wait for each re-translation to finish, record its translation ID, error
    counts, and any pre- or post-processing in the tracker, and compare the
    counts with the previous iteration. Repeat until no errors remain or all
    options are exhausted.
-   Report the final SQL from the tracked iteration, the pre- and
    post-processing you applied, and any errors that remain.

## Reference Lookup Index

Use these reference guides when troubleshooting errors or authoring
configuration files:

### Troubleshooting by Error Effect

Effect          | Common Causes                                                                              | Reference Guide
:-------------- | :----------------------------------------------------------------------------------------- | :--------------
`CORRECTNESS`   | Syntax errors, unescaped literals, application script wrappers, `NoSuchFunction`.          | [effect_correctness.md](references/effect_correctness.md)
`COMPLETENESS`  | Missing tables, views, columns (`RelationNotFound`, `AttributeNotFound`), DDL suggestions. | [effect_completeness.md](references/effect_completeness.md)
`COMPATIBILITY` | Functions or features without direct GoogleSQL mapping.                                    | [effect_compatibility.md](references/effect_compatibility.md)

### Configuration & Setup Guides

Task                    | Description                                                                                                                                                                                                                                                              | Reference Guide
:---------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------
**YAML Configurations** | Database/schema redirection, name mapping, table partitioning and clustering injection, optimizer transformations, statement rewriters, and environment settings. Schemas in `assets/translation_config_schemas/` and examples in `assets/translation_config_examples/`. | [translation_yaml_config.md](references/translation_yaml_config.md)
**MCP Server Setup**    | Configuring the remote BigQuery Migration Service MCP server, OAuth scopes, and IAM roles.                                                                                                                                                                               | [mcp_config.md](references/mcp_config.md)

### Dialect-Specific Gotchas

Dialect       | Key Considerations                                                    | Reference Guide
:------------ | :-------------------------------------------------------------------- | :--------------
**Teradata**  | SET/MULTISET tables, `SAMPLE` clause, primary index mapping.          | [teradata_gotchas.md](references/teradata_gotchas.md)
**Oracle**    | PL/SQL procedures, `ROWNUM` emulation, outer join `(+)`, sequences.   | [oracle_gotchas.md](references/oracle_gotchas.md)
**Snowflake** | Dynamic templates, `USE` statements, metadata merging, lateral joins. | [snowflake_gotchas.md](references/snowflake_gotchas.md)
