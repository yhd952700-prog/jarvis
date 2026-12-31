    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-mlrun-discovery)" \
    gcloud alpha mldiagnostics machine-learning-run list \
      --location={region} \
      --project={project_id} \
      --page-size=50 \
      --filter='{camel_case_filter}' \
      --limit=25 \
      --format=json </dev/null
    ```

3.  **Enforce canonical schema rules:**
    -   **Filter on `runPhase`, NEVER `state`:** Use `runPhase=ACTIVE`,
        `runPhase=COMPLETED`, or `runPhase=FAILED`. The deprecated `state`
        field is never populated by the API and always returns zero matches.
    -   **Match orchestrator names accurately:** Valid live values are `GKE`,
        `SLURM`, and `CUSTOM`. Standalone Compute Engine GPU/TPU VMs emit
        `orchestrator=CUSTOM` with `workloadDetails.custom.*` (never `GCE`).
    -   Consult [Filter Syntax and Pagination](references/filter-syntax.md) for
        exact camelCase filter expressions and cross-run config comparisons,
        and [Workload and Target Mapping](references/workload-mapping.md) to
        match GKE, Slurm, or Compute Engine / Custom workloads and canonical
        `run_id` values.

### Step 3: Expand Run Inventory, Targets, and Profiler Sessions

Run all three read-only commands for the resolved `{run_id}`:

```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-mlrun-discovery)" \
gcloud alpha mldiagnostics machine-learning-run describe {run_id} \
  --location={region} \
  --project={project_id} \
  --format=json </dev/null

CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-mlrun-discovery)" \
gcloud alpha mldiagnostics profiler-target list \
  --machine-learning-run={run_id} \
  --location={region} \
  --project={project_id} \
  --format=json </dev/null

CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-mlrun-discovery)" \
gcloud alpha mldiagnostics profiler-session list \
  --machine-learning-run={run_id} \
  --location={region} \
  --project={project_id} \
  --format=json </dev/null
```

Extract and present a normalized inventory summary:

-   **Run metadata:** Canonical `run_id` (suffix of `name`), `displayName`,
    `orchestrator`, `runPhase`, `errorDetails`, `runSet`, `runGroup`,
    `artifacts.gcsPath`, `configs.hardwareConfigs`, `configs.softwareConfigs`,
    `tools[]`, and `continuousProfilingSweep`.
-   **Targets (live vs. persisted):**
    -   For `ACTIVE` runs, report live capture targets from
        `profiler-target list` (`name` suffix = target ID / GKE pod name;
        `hostname` = node/VM hostname; `nodeIndex`).
    -   For `COMPLETED` or `FAILED` runs, `profiler-target list` returns `[]`.
        Fall back to persisted `workloadDetails.targets[]` from
        `machine-learning-run describe` (`displayName`, `hostname`,
        `instanceId`, `state`, `zone`).
-   **Profiler sessions:** List `name`, `kind`, `state`, `createTime`,
    `autoCaptured` (distinguish auto-captured degradation traces from manual
    captures), `storageFolderUri`, `dashboardUri`, `analysisExecution`, and
    `analysisReport`. For disaggregated RL runs, separate `actor_invocation_*`
    and `rollout_invocation_*` sessions (see
    [Workload and Target Mapping](references/workload-mapping.md)).
-   **Cloud Console deep links (run details page):**
    -   Cluster Director (Slurm, Compute Engine / Custom VMs, and general runs):
        `https://console.cloud.google.com/cluster-director/diagnostics/details/{region}/{run_id}?project={project_id}`
    -   GKE AI/ML (GKE runs):
        `https://console.cloud.google.com/kubernetes/aiml/run/{region}/{run_id}?project={project_id}`

### Step 4: Verify Completeness and Respect Discovery Boundaries

Verify before replying:
-   [ ] Zone normalized to parent region without unauthorized `us-central1` fallback.
-   [ ] Canonical `run_id`, `runPhase`, `orchestrator`, and `artifacts.gcsPath` reported.
-   [ ] Persisted `workloadDetails.targets[]` checked whenever `profiler-target list` is `[]`.
-   [ ] Every session lists `storageFolderUri`, `dashboardUri`, and `autoCaptured` status.

Transition cleanly to the matching sibling skill rather than exceeding discovery
scope:

| User Need or Discovery Finding | Next Step / Target Skill | Identifiers to Pass |
| :--- | :--- | :--- |
| `runPhase == FAILED`, non-empty `errorDetails`, hang/slowdown investigation, or root-cause analysis | Report verbatim `errorDetails`, state that root-cause diagnosis is out of scope for `mldiagnostics-mlrun-discovery`, and hand off to `mldiagnostics-run-analysis` (for GKE TPU hangs or slowdowns see also `gke-ai-troubleshooting-tpu-mxla-hang` / `gke-ai-troubleshooting-tpu-performance-degradation` or [GKE Workload Monitoring](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md), and for Slurm or Compute Engine see [View ML Diagnostics runs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/view-runs.md)) | `{run_id}`, `{region}`, `{project_id}`, `workloadDetails` |
| Trigger a new on-demand, continuous, or snapshot profile capture | Transition directly to `mldiagnostics-profile-capture` (or see [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md)) | `{run_id}`, `{region}`, `{project_id}`, live target IDs |
| Import or scan existing `.xplane.pb` traces already stored in Cloud Storage or local disk | Transition directly to `mldiagnostics-byo-profile` (or see [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)) | `{project_id}`, `{region}`, GCS or local trace path |
| API disabled, IAM denied, missing charts, or daemon not registering targets | Transition directly to `mldiagnostics-infra-setup` (or see [ML Diagnostics overview](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/overview.md)) | `{project_id}`, target orchestrator |

**NEVER** execute or prescribe `monitored-events list`/`describe` or agentic AI
profile analysis commands inside this discovery skill—and do not load sibling
skill workflows to run root-cause analysis on a failed run during discovery;
finish the discovery report (surfacing `runPhase`, verbatim `errorDetails`, and
`artifacts.gcsPath`) and hand off `{run_id}`, `{region}`, `{project_id}`, and
`workloadDetails` to `mldiagnostics-run-analysis` instead.

## Read-Only Scope

Discovery commands are strictly read-only, create no billable resources, and do
not modify or delete `MachineLearningRun` records.

## Official Documentation

-   [ML Diagnostics overview](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/overview.md)
-   [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
-   [View ML Diagnostics runs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/view-runs.md)
-   [GKE Workload Monitoring](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)
-   [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md)
