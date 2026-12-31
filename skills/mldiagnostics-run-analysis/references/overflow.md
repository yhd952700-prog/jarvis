    `perf-check-{timestamp_utc}`), and planned `monitored-events describe`
    polling until `analysisExecution.phase` reaches `SUCCEEDED` or `FAILED`.
    Wait for confirmation:

    ```bash
    gcloud alpha mldiagnostics monitored-events create {monitored_event_id} \
      --machine-learning-run={run_id} --location={region} --project={project_id} \
      --analyzer-type={analyzer_type} --format=json
    ```

4.  Poll `monitored-events describe {monitored_event_id}` until
    `analysisExecution.phase` reaches `SUCCEEDED` or `FAILED` (typically 1 to 10
    seconds; inspect `analysisExecution.status` on failure).
5.  **IAM fallback:** If `create` returns `PERMISSION_DENIED`, note that
    `hypercomputecluster.monitoredEvents.create` is required
    (`roles/hypercomputecluster.editor`), route IAM setup to
    `mldiagnostics-infra-setup`, and fall back to Step 2.

### Step 2: Collect and Interpret All `MonitoredEvent` Analyzer Reports

Always chain `list` with per-event `describe`, because `monitored-events list`
strips `analyzerReports[]` (`RemoveAnalyzerReports` hook):

```bash
gcloud alpha mldiagnostics monitored-events list \
  --machine-learning-run={run_id} --location={region} --project={project_id} --format=json </dev/null
```

If `monitored-events list` returns `[]` on a `FAILED` run (common on non-GKE
runs or pre-warmup crashes), then report `errorDetails` from Step 1 and proceed
directly to Step 3. Otherwise, for each relevant event (prioritizing `HANG`,
`SLICE_DEGRADATION`, `PERFORMANCE_DEGRADATION`, `TERMINATION`,
`ORCHESTRATOR_INTERRUPTION`, and `ON_DEMAND_ANALYSIS`), run:

```bash
gcloud alpha mldiagnostics monitored-events describe {event_id} \
  --machine-learning-run={run_id} --location={region} --project={project_id} --format=json </dev/null
```

Report **all** `analyzerReports[]` entries verbatim: group **`DETECTED`**
findings (exact `analyzer` name, `details`, `recommendedActions[]`, affected
instance IDs, and `autoCaptureDetails[]`) separately from **`NOT_DETECTED`**
entries.

Enforce these verified guardrails (full details in
[On-Demand Analysis and Monitored Events](references/on-demand-analysis-and-events.md)):

1.  **15-minute `PERFORMANCE_DEGRADATION` warmup gate:** Baseline duty-cycle
    comparison needs at least 15 minutes of active runtime (explicitly note
    ignoring `"0001-01-01T00:00:00Z"` on active runs). Zero
    `PERFORMANCE_DEGRADATION` events under 15 minutes (or baseline `0`) is
    **not** proof of healthy execution.
2.  **`TERMINATION` suppression rule:** `TERMINATION` events are suppressed when
    all pods reached `Succeeded`, when the workload was deleted while running
    (`WORKLOAD_DELETED`), when an open `HANG`, `SLICE_DEGRADATION`, or
    `ORCHESTRATOR_INTERRUPTION` event covers the termination, or when no
    terminated instance mappings exist.
3.  **`MXLA Hang Analyzer` taxonomy and `UNKNOWN` rule:** Separate compiler or
    HLO divergence (`DIFFERENT_MODULE`, `FINGERPRINT_MISMATCH`,
    `LAUNCHES_ORDER_INCONSISTENT`) and host queueing or input stalls
    (`DATA_INPUT_STALL`, `PROGRAM_NOT_QUEUED`) from hardware or fabric faults
    (`BAD_TPU_CHIP`, `BAD_SC_CHIP`, `NETWORKING_ISSUE`, `ICI_ERROR`,
    `UNRECOVERABLE_ERROR`) and `UNKNOWN` or `NOT_DETECTED`. **Never** recommend
    cordoning, draining, or replacing nodes on compiler divergence, host stalls,
    `UNKNOWN`, or `NOT_DETECTED` (link `https://openxla.org/xla/hlo_dumps`).
4.  **`SliceHealthAnalyzer` (`SLICE_HEALTH`) guardrail:** **Never** recommend
    blind node replacement when only workload resource bottlenecks fire
    (`HBM Capacity`, `Host Memory Utilization`, `CPU Utilization` analyzers),
    when `SliceHealthAnalyzer` reports an undetermined cause without verified
    node health evidence, on `SI_USER`/`SIGKILL` app kills, or by running
    `gcloud compute instance-groups managed` on GKE-managed node pools.

### Step 3: Collect or Re-Trigger Automated Profile `/analysis` Reports

Read [Automated Profile Analysis and Routing](references/profile-analysis-and-routing.md)
and list sessions:

```bash
gcloud alpha mldiagnostics profiler-session list \
  --machine-learning-run={run_id} --location={region} --project={project_id} --format=json </dev/null
```

Flag **`autoCaptured: true`** sessions (and linked `monitoredEvents[]`), group
disaggregated RL (`actor_invocation_*` and `rollout_invocation_*`) and
PyTorch-TPU timestamp-split sessions, and always surface `storageFolderUri` and
`dashboardUri`.

When `analysisReport.reportUri` is set (`phase` is `SUCCEEDED` or `FAILED`),
verify it matches the `machinelearningtools.googleusercontent.com` proxy regex
in the reference doc (no `@`, quotes, or whitespace), store it in `REPORT_URI`,
and run `GET` via `curl --config -` on `stdin` (never pass bearer tokens on
CLI `argv`) following [Usage Attribution](references/attribution.md):

```bash
curl -sS --proto =https --proto-redir =https -w "\n%{http_code}" \
  --config - "${REPORT_URI}&format=json" <<EOF
header = "Authorization: Bearer $(gcloud auth print-access-token)"
EOF
```

Parse `DiagnosisResponse` and extract fields under
`analysis.profile_analysis_report.*` (`overall_health`, `status`, `summary`,
`overview`, `kpi_metrics`, `roofline_analysis`, `memory_analysis`,
`hlo_op_profile`, `llo_analysis`, `kernel_stats`, and prioritized `findings[]`
with `action_items[]`, `verification_evidence`, and `impact_and_gain`).

-   **Failure-safety invariant:** If HTTP status is non-`2xx` (including `404`
    `analysis report not found` or `401`/`403`), the body is non-JSON HTML,
    `analysis_execution.phase == "FAILED"`, `analysis.error_report` is present,
    or `analysis.profile_analysis_report.status == "FAILED"`, then treat the
    report strictly as **`FAILED`** (**never** infer `OPTIMAL`) and route to
    `dashboardUri` and `storageFolderUri`.
-   **Optional confirmed re-analysis (`force_reanalysis=true`):** Only when
    `analysisExecution.phase` is `FAILED`, the fetched report failed (HTTP `404`
    or `status == "FAILED"`), or the report is stale, **and** `REPORT_URI`
    passes the same proxy hostname validation, offer async
    `POST "${REPORT_URI}&force_reanalysis=true"` after user confirmation
    (returns `202 Accepted` with `PENDING`, clears `reportUri` while
    `PENDING`/`RUNNING`, and ignores `force_reanalysis=true` while running).
    If `phase` is `PHASE_UNSPECIFIED` with no `reportUri`, then report that
    automated analysis was not enabled or triggered and route to `dashboardUri`.

### Step 4: Present Actionable Summary Report, Links, and Next-Step Routing

Always emit the matching Google Cloud console deep link:

-   **GKE:**
    `https://console.cloud.google.com/kubernetes/aiml/run/{region}/{run_id}?project={project_id}`
    (also mention the Cluster Director URL below for multi-orchestrator views).
-   **Slurm or Compute Engine / Custom:** `https://console.cloud.google.com/cluster-director/diagnostics/details/{region}/{run_id}?project={project_id}`

Present the synthesized report using these five sections (never dump raw
`kpi_metrics` or `hlo_op_profile` JSON):

1.  **`### Run Summary`:** `{run_id}`, `{orchestrator}`, `{run_phase}`, elapsed
    duration, console link, and a 1 to 2 sentence verdict (including
    `errorDetails` or the 15-minute warmup caveat when applicable).
2.  **`### Detected Issues (DETECTED)`:** Each `DETECTED` entry with
    `{analyzer}`, `{event_type}`, `{event_id}`, affected instance IDs, verbatim
    `details`, verbatim `recommendedActions[]`, and linked `autoCaptured`
    session ID (or `"None detected"`).
3.  **`### Ruled Out (NOT_DETECTED)`:** Compact list of analyzers that returned
    `NOT_DETECTED`.
4.  **`### Profiler Sessions & Automated Analysis`:** Markdown table
    (`Session | Type | Analysis Status | Health | Links` with
    `[XProf UI]({dashboard_uri})` and `{storage_folder_uri}`), then headline
    `overall_health`, `kpi_metrics`, and prioritized `findings[]` and
    `action_items[]` (or explicit **`FAILED`** notice with
    `analysisExecution.status` and confirmed `force_reanalysis=true` option).
5.  **`### Recommended Next Steps`:** 1 to 3 concrete actions from this routing
    table:

| Observed Finding or Scenario | Recommended Next-Step Skill or Tool | Context and Identifiers to Pass |
| :--- | :--- | :--- |
| GKE TPU multi-slice stall (`HANG`, `HANG_DETECTED`, `MXLA Hang Analyzer`) | `gke-ai-troubleshooting-tpu-mxla-hang` | `{project_id}`, `{region}`, `cluster`, `namespace`, `workloadDetails`, `{event_id}` or `MonitoredEvent` |
| GKE TPU slowdown (`PERFORMANCE_DEGRADATION` or `SLICE_DEGRADATION`) | `gke-ai-troubleshooting-tpu-performance-degradation` | `{project_id}`, `{region}`, `cluster`, `workloadDetails`, `analyzerReports[]` |
| Trace drill-down (report missing or `FAILED`, `NEEDS_ATTENTION`, GPU run, or HLO/roofline/memory/kernel request) | Managed XProf UI (`dashboardUri`), optional external [OpenXLA XProf repository](https://github.com/openxla/xprof) (if installed; not bundled in `google/skills`), and [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof) | `storageFolderUri`, `dashboardUri` |
| Active run (`runPhase == "ACTIVE"`) with zero `ProfilerSessions` | `mldiagnostics-profile-capture` | `{project_id}`, `{region}`, `{run_id}` |
| Non-GKE-TPU run (Slurm, Compute Engine / Custom, or GPU) with empty `monitored-events` or needing raw logs/metrics | Cloud Logging, Cloud Monitoring, or Slurm `scontrol` and host logs (with [View ML Diagnostics runs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/view-runs.md)) | `{run_id}`, `orchestrator`, `errorDetails`, `workloadDetails`, Console link |
| `SERVICE_DISABLED` or IAM `PERMISSION_DENIED` | `mldiagnostics-infra-setup` | `{project_id}`, target orchestrator |

## Verification Checklist

Verify before completing (validate -> fix -> repeat):

-   [ ] Resolved `{project_id}`, normalized `{region}`, and verified `{run_id}` with attributed `machine-learning-run describe` (ignoring `"0001-01-01T00:00:00Z"`).
-   [ ] Obtained explicit confirmation before `monitored-events create`, REST `POST` (`force_reanalysis=true`), REST `DELETE`, API enablement, or `gcloud components install alpha`.
-   [ ] Chained `monitored-events list` with `monitored-events describe`, separating `DETECTED` and `NOT_DETECTED` entries.
-   [ ] Applied the 15-minute warmup gate, `TERMINATION` suppression rule, and no-blind-node-replacement guardrails.
-   [ ] Treated non-`2xx`, HTML, `analysis_execution.phase == "FAILED"`, `error_report`, and `status == "FAILED"` `/analysis` responses strictly as `FAILED` (never `OPTIMAL`).
-   [ ] Included the matching Google Cloud console link, 5-section output structure, and attribution-free manual snippets.

## Read-Only Scope, Cost Awareness, and Cleanup

All diagnostic inspection commands (`describe`, `list`, `/analysis` `GET`) are
read-only and create no new billable resources. Active billing is still required
([Google Cloud pricing](https://cloud.google.com/pricing),
[Cloud Storage pricing](https://cloud.google.com/storage/pricing)).

`monitored-events create` creates a monitored event metadata record. Because
`gcloud alpha mldiagnostics monitored-events` has no `delete` subcommand, remove
a record only after explicit user confirmation using the `v1alpha` REST `DELETE`
escape hatch in
[On-Demand Analysis and Monitored Events](references/on-demand-analysis-and-events.md).

## Official Documentation

-   [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
-   [ML Diagnostics overview](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/overview.md)
-   [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
-   [GKE Workload Monitoring](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)
-   [View ML Diagnostics runs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/view-runs.md)
-   [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof)
-   [Google Cloud locations](https://cloud.google.com/about/locations)
-   [Google Cloud pricing](https://cloud.google.com/pricing)
-   [Cloud Storage pricing](https://cloud.google.com/storage/pricing)
