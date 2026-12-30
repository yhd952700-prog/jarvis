    -   The backend scanner strictly indexes files ending in **`.xplane.pb`**
        and ignores `.pftrace.gz`, `.pt.trace.json`, `.hlo_proto.pb`, and
        `.op_stats_v2.pb`.
2.  **Deterministic staging (ONLY for local disk, bare bucket root, or
    inaccessible cross-project buckets):**
    Use `scripts/stage_byo_profile.sh` **only** when traces are on local disk,
    sitting directly at a bare bucket root (`gs://{bucket}/*.xplane.pb`, which
    causes a broken `"."` folder path in the scanner), or stored in a
    cross-project bucket where granting P4SA bucket access is not feasible.
    -   **Always preview with `--dry-run` first:**

        ```bash
        bash scripts/stage_byo_profile.sh \
          --source {local_path_or_gs_uri} \
          --dest-gcs gs://{dest_bucket}/{prefix} \
          --session-id {session_slug} \
          --project {project_id} \
          --dry-run
        ```

        Pass `--no-attribution` if the user opted out of usage attribution.
        Inspect the JSON output (`files_found`, `session_folder_uri`,
        `gcs_path`, `warnings`) and resolve any exit-code `2` validation error
        (missing `.xplane.pb` files or duplicate multi-host basenames).
    -   **Explicit confirmation gate:** Before uploading to Cloud Storage, show
        the target `session_folder_uri` and file count and obtain **explicit
        user confirmation**, then re-run `scripts/stage_byo_profile.sh` without
        `--dry-run`.

### Step 2: Create the Read-Only BYO `MachineLearningRun`

Obtain **explicit user confirmation** before executing
`machine-learning-run create` (unless the user explicitly requested execution in
their prompt). Choose a descriptive positional `{run_id}` (for example,
`byo-{slug}-{YYYYMMDD-HHMMSS}`) and `--display-name`:

```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-byo-profile)" \
gcloud alpha mldiagnostics machine-learning-run create {run_id} \
  --location={region} \
  --project={project_id} \
  --gcs-path=gs://{bucket}/{narrow_prefix} \
  --display-name={display_name} \
  --tools=xprof \
  --labels="created_by=cli,list_existing_sessions_only=true" \
  --format=json
```

**Strict BYO guardrails:**

-   **ALWAYS omit `--orchestrator`** and all `--gke-*`, `--slurm-*`, and
    `--custom-*` flags. Omitting them leaves `orchestrator` as
    `ORCHESTRATOR_UNSPECIFIED` (immutable after creation); never mislabel
    standalone BYO traces as `CUSTOM`.
-   **`list_existing_sessions_only=true`** tells the backend to scan
    `--gcs-path` verbatim (without appending `{run_id}/plugins/profile/`) and
    forces `runPhase: COMPLETED` (immutable; no live captures or updates).
-   If `machine-learning-run create` fails with `PERMISSION_DENIED` on
    `storage.buckets.get`, look up the project number (`gcloud projects describe
    {project_id} --format="value(projectNumber)"`) and follow the P4SA IAM
    remediation in
    [GCS Scanned Layout and Edge Cases](references/gcs-scanned-layout.md).

### Step 3: Discover `KIND_SCANNED` Sessions and Return Managed XProf URIs

List the scanned sessions under the BYO run:

```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-byo-profile)" \
gcloud alpha mldiagnostics profiler-session list \
  --machine-learning-run={run_id} \
  --location={region} \
  --project={project_id} \
  --format=json
```

Report every discovered session's `name`, `kind` (`KIND_SCANNED`),
`storageFolderUri`, `dashboardUri`, and the Cluster Director run details Console
deep link:

```text
https://console.cloud.google.com/cluster-director/diagnostics/details/{region}/{run_id}?project={project_id}
```

Handle post-create edge cases immediately:

-   **`dashboardUri` is empty (`""`):** The managed XProf proxy for the run is
    still `STATE_PROVISIONING`. Wait briefly and re-run `profiler-session list`
    — `dashboardUri` populates automatically once the XProf tool reaches
    `STATE_ACTIVE`.
-   **Empty session list (`[]`):** Verify that at least one `*.xplane.pb` file
    exists in a subdirectory under `--gcs-path` (non-`.xplane.pb` files are
    ignored) and that `--gcs-path` is narrow enough not to trigger the 30-second
    `DeadlineExceeded` listing timeout.
-   **Rescanning future uploads:** New `.xplane.pb` session folders added later
    under the same `--gcs-path` appear automatically on subsequent
    `profiler-session list` calls without recreating the run (avoid duplicate
    leaf folder names across nested paths, because the scanner keys sessions by
    leaf directory basename).

### Step 4: Verify, Handle Cost Awareness, Teardown, and Hand Off

Run this verification checklist before closing:

-   [ ] Zone normalized to parent region without unauthorized `us-central1`
    fallback.
-   [ ] Existing accessible GCS prefixes used zero-copy directly (no
    unnecessary `gcloud storage cp` or staging script).
-   [ ] Local, bucket-root, or cross-project staging ran `--dry-run` first and
    obtained explicit user confirmation before uploading.
-   [ ] `machine-learning-run create` omitted `--orchestrator` and all workload
    detail flags, set `--tools=xprof`, and passed
    `--labels="created_by=cli,list_existing_sessions_only=true"`.
-   [ ] `profiler-session list` returned `KIND_SCANNED` sessions with
    `storageFolderUri`, `dashboardUri` (re-polled if `STATE_PROVISIONING`), and
    the Console link.

## Cost Awareness and Teardown

Point users to official pricing pages rather than hardcoding rates (an active
billing account is required even when usage stays within free tiers):

-   [Cloud Storage pricing](https://cloud.google.com/storage/pricing) — trace
    storage and managed XProf cache objects stored under the configured bucket
    incur standard Cloud Storage storage and operations charges.

Request **explicit user confirmation** before executing teardown commands:

-   **Delete the BYO `MachineLearningRun` metadata record:**

    ```bash
    gcloud alpha mldiagnostics machine-learning-run delete {run_id} \
      --location={region} \
      --project={project_id} \
      --force
    ```

    `--force` removes the `MachineLearningRun` and its child `ProfilerSession`
    metadata records cleanly while leaving your Cloud Storage `.xplane.pb` trace
    files completely intact. Because `--force` only instructs the API to delete
    child sessions and `gcloud` still prompts interactively
    (`Do you want to continue (Y/n)?`), agents executing teardown directly after
    explicit user confirmation should pass `--quiet` alongside
    `CLOUDSDK_METRICS_REQUEST_ATTRIBUTION` (per `references/attribution.md`),
    while omitting both from copy-pasteable user commands.
-   **Delete staged Cloud Storage trace blobs (only if explicitly requested):**
    `gcloud storage rm -r {session_folder_uri} --project={project_id}`
    (irreversible; confirm separately before deleting user traces).

## Official Documentation

-   [Google Cloud CLI installation](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
-   [ML Diagnostics overview](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/overview.md)
-   [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md)
-   [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
-   [View ML Diagnostics runs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/view-runs.md)
