    *   *Remediation:* Migrate to Vertex AI operators.
*   **Scan Command (Dataflow):**

    ```bash
    grep -rn -E "CreateDataPipelineOperator|RunDataPipelineOperator" ./dags
    ```

    *   *Remediation:* Replace with
        `DataflowCreatePipelineOperator`/`DataflowRunPipelineOperator`.
*   **Scan Command (Life Sciences):**

    ```bash
    grep -rn "LifeSciencesRunPipelineOperator" ./dags`
    ```

    *   *Remediation:* Migrate to Google Cloud Batch operators
        (`BatchCreateJobOperator`).
*   **Scan Command (ADLS to GCS):** `grep -rn "ADLSToGCSOperator" ./dags`
    *   *Remediation:* Ensure `file_system_name` is provided.

--------------------------------------------------------------------------------

### 3.3 Airflow 3 Migration checks

Use instructions from [references/airflow-3.md](references/airflow-3.md) when
migrating to Airflow 3.

--------------------------------------------------------------------------------

## Phase 4: Deployment & Verification

*Perform deployment and verification steps only if explicitly requested to do
so.*

### 4.1 Static Verification (when migrating to Airflow 3)

After applying code changes for Airflow 3, verify syntax correctness. If
available in the development environment, run static lint checks:

```bash
ruff check {target_dag_file} --select AIR30
```

Resolve any reported deprecation warnings before finalization. If ruff is not
available, recommend installing one.

### 4.2 Deployment to MSAA

#### 4.2.1 Get Target GCS Bucket Path (only when requested)

```bash
gcloud composer environments describe <TARGET_ENV> \
    --location <TARGET_REGION> \
    --format="value(config.dagGcsPrefix)"
```

*Expected Output:* `gs://<target-bucket-name>/dags`

### 4.2 Upload Modified DAGs and Bucket Dependencies (Only when requested)

*Perform this step only if explicitly requested to do so.* Copy the modified
DAGs and any backed-up bucket dependencies from your local workspace to the
target GCS bucket. *If you skipped the inspection step, ensure you have the
correct `<target-bucket-name>`.*

1.  **Upload DAGs:**

    ```bash
    gcloud storage cp -r ./dags/* gs://<target-bucket-name>/dags/
    ```

2.  **Upload Other Bucket Dependencies (If applicable):**

    ```bash
    gcloud storage cp -r ./migration_workspace/<dependency-folder> gs://<target-bucket-name>/<dependency-folder>
    ```

### 4.3 Verify DAGs via Airflow CLI

*Perform this step only if explicitly requested to upload modified DAGS to a
target environment (and after uploading).*

You can verify that your DAGs have been successfully uploaded, parsed, and
registered by the Airflow scheduler in the target environment using the Airflow
CLI.

1.  **List Registered DAGs:** Run the following command to list all DAGs
    registered in the target environment. Verify that your migrated DAGs appear
    in this list.

    ```bash
    gcloud composer environments run <TARGET_ENV> \
        --location <TARGET_REGION> \
        dags list
    ```

2.  **Check for Import Errors:** If some DAGs are missing from the list, or to
    ensure there are no parsing issues, check for import errors:

    ```bash
    gcloud composer environments run <TARGET_ENV> \
        --location <TARGET_REGION> \
        dags list-import-errors
    ```

    *Expected Output:*

    *   If there are no errors, the command will output `No data found`.
    *   If there are errors, it will list the file path and the traceback of the
        error.

*Note: It may take a couple of minutes for the Airflow scheduler to parse the
new files and for changes to reflect in these commands.*

### 4.4 Verify in Cloud Logging

*Perform this step only if explicitly requested to upload modified DAGS to a
target environment (and after uploading).* Monitor Cloud Logging for the target
environment to detect any runtime errors or import errors.

Run the following query in the **GCP Cloud Logging Console** (or via `gcloud
logging read`):

```query
resource.type="cloud_composer_environment"
resource.labels.environment_name="<TARGET_ENV>"
log_id("airflow-scheduler")
severity>=ERROR
```

--------------------------------------------------------------------------------

## Appendix: Local Environment Verification

If you want to verify your changes locally before deploying to the target
environment, you can use the Composer Local Development CLI tool
(`composer-dev`). Use
[references/local-development-environment.md](references/local-development-environment.md)
as a reference for interactions with local development environments.
