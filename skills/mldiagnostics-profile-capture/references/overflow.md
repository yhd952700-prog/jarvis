4.  **`artifacts.gcsPath` configured:** Strictly required for
    `start-continuous-profiling` (`INVALID_ARGUMENT: run artifacts are not
    configured`); default bucket auto-resolution does not run on continuous
    sweeps.
5.  **Non-empty `profiler-target list`:** If `[]`, then stop and diagnose using
    [Capture Troubleshooting](references/capture-troubleshooting.md).
6.  **Classify `continuousProfilingSweep` state** using the 3-state table in
    Step 2. When the user requests `start-continuous-profiling`, also run
    attributed `profiler-session list` to confirm no session is currently
    `ACTIVE` (`FAILED_PRECONDITION`).

### Step 2: Enforce 3-State Sweep Gate, Collect Missing Inputs, and Confirm

Check `continuousProfilingSweep` from `machine-learning-run describe`:

| `continuousProfilingSweep` State | Allowed Actions | Blocked Actions and Safe Redirect |
| :--- | :--- | :--- |
| **Inactive** (absent, `CANCELLED`, or `FAILED`) | 1. `profiler-session capture {session_id} --kind=on-demand` (requires `--duration`)<br>2. `machine-learning-run start-continuous-profiling` (JAX/vLLM/Tunix; not TorchTPU) | `capture --kind=snapshot` (`FAILED_PRECONDITION`). On `FAILED` with non-empty `sweepId`, `stop-continuous-profiling` sends best-effort daemon cleanup signals rather than acting as a pure no-op. |
| **Starting / Pending** (`STATE_UNSPECIFIED` or `ACTIVE` with non-empty `sweepId`) | 1. Wait and re-run `machine-learning-run describe` until `state == "SUCCEEDED"`<br>2. User-confirmed `stop-continuous-profiling` if the sweep is stuck | Blocks `on-demand`, `start-continuous-profiling`, **and `snapshot`** (`FAILED_PRECONDITION: continuous profiling is not active for run ...`). |
| **Ready / Running** (`SUCCEEDED` with non-empty `sweepId`) | 1. `profiler-session capture {session_id} --kind=snapshot` (targets must be a subset of `continuousProfilingSweep.profilerTargets`; omit `--duration`)<br>2. User-requested `stop-continuous-profiling` (stops all sweep targets; no `--targets` flag) | Blocks `on-demand` and `start-continuous-profiling` (`FAILED_PRECONDITION`). If the user wants `on-demand` or different sweep targets/port/tracer settings, then propose confirmed `stop-continuous-profiling` first. |

**Zero-assumption bundled input collection:** Do **not** silently pick targets,
duration, or tracer settings on the user's behalf. If any required detail
(action/mode, `--targets`, `--duration` for `on-demand`, optional tracer levels
or custom port) is missing from the prompt, then show the discovered sweep
state, live target IDs (noting the `2 GB` per-host buffer limit and recommending
1 to 4 representative hosts on large clusters), and CLI defaults from
[Tracer Levels and Port Reference](references/tracer-levels.md), and ask for
**all missing inputs in one prompt**.

**STOP before any mutation (mandatory confirmation gate):** **NEVER** execute
`profiler-session capture`, `start-continuous-profiling`, or
`stop-continuous-profiling` autonomously, even if the user prompt already
supplies all targets, duration, and tracer settings. After Step 1 read-only
pre-flight, stop and present: (1) the exact command, (2) targets, tracer
settings, and side effects, (3) that `capture` returns immediately while still
`ACTIVE` alongside the planned Step 3 `describe` and `list` polling for
`storageFolderUri` and `dashboardUri`, and (4) the Step 3 Cloud Console link,
then wait for explicit approval. **NEVER** stop a sweep automatically after a
snapshot.

**Command templates (exact flags from
[Tracer Levels and Port Reference](references/tracer-levels.md)):**

-   **On-demand capture** (auto-generate DNS-safe `{session_id}` such as
    `on-demand-{timestamp_utc}`, `<= 63` chars, unless supplied; if the workload
    uses a non-`9999` port, then use the `v1alpha` REST escape hatch in
    [Tracer Levels and Port Reference](references/tracer-levels.md)):

    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
    gcloud alpha mldiagnostics profiler-session capture {session_id} \
      --machine-learning-run={run_id} --location={region} --project={project_id} \
      --kind=on-demand --targets={target_1},{target_2} --duration={duration} \
      --host-tracer-level=host-tracer-level-info \
      --device-tracer-level=device-tracer-level-enabled \
      --python-tracer-level=python-tracer-level-disabled --format=json
    ```

-   **Start continuous profiling (Preview)** (**NEVER** pass
    `--host-tracer-level`, `--python-tracer-level`, or `--duration` because the
    circular buffer bounds device traces only; add `--xprof-server-port={port}`
    only for a custom non-`9999` port; always note that sweeps stay active until
    explicitly stopped by the user with `machine-learning-run
    stop-continuous-profiling` without `--targets`):

    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
    gcloud alpha mldiagnostics machine-learning-run start-continuous-profiling \
      --machine-learning-run={run_id} --location={region} --project={project_id} \
      --targets={target_1},{target_2} --device-tracer-level=enabled
    ```

-   **Capture snapshot from Ready (`SUCCEEDED`) sweep** (**OMIT** `--duration`
    and all tracer-level flags; `--targets` must be a subset of
    `continuousProfilingSweep.profilerTargets`):

    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
    gcloud alpha mldiagnostics profiler-session capture {session_id} \
      --machine-learning-run={run_id} --location={region} --project={project_id} \
      --kind=snapshot --targets={sweep_target_1} --format=json
    ```

-   **Stop continuous profiling (ONLY on explicit user request; no
    `--targets`):**
    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
    gcloud alpha mldiagnostics machine-learning-run stop-continuous-profiling \
      --machine-learning-run={run_id} --location={region} --project={project_id}
    ```

### Step 3: Wait for Upload and Inspect Captured Session

`profiler-session capture` returns immediately after dispatching the signal to
the node daemon while the session is still `state: "ACTIVE"`. Wait for
`duration` plus a 15 to 30 second upload buffer, then run both read-only checks:

```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
gcloud alpha mldiagnostics profiler-session describe {session_id} \
  --machine-learning-run={run_id} --location={region} --project={project_id} --format=json </dev/null

CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
gcloud alpha mldiagnostics profiler-session list \
  --machine-learning-run={run_id} --location={region} --project={project_id} --format=json </dev/null
```

Report `state`, per-target entries in the `targetSessions` map (keyed by target
resource name), `storageFolderUri`, `dashboardUri`, and the Cloud Console link:

-   **GKE:** `https://console.cloud.google.com/kubernetes/aiml/run/{region}/{run_id}?project={project_id}`
-   **Slurm or Compute Engine / Custom:** `https://console.cloud.google.com/cluster-director/diagnostics/details/{region}/{run_id}?project={project_id}`

### Step 4: Verify, Clean Up on Request, Troubleshoot, and Hand Off

If a capture fails or targets are missing, then consult
[Capture Troubleshooting](references/capture-troubleshooting.md).

Verify before completing (validate -> fix -> repeat):

-   [ ] Pre-flight `describe` and `profiler-target list` confirmed `ACTIVE` run,
    non-empty targets, and valid 3-state `continuousProfilingSweep` action.
-   [ ] You requested all missing capture parameters in one prompt without
    assumptions and obtained explicit confirmation before any mutation.
-   [ ] Exact CLI flags matched the command (`--duration` and long tracer flags
    only on `on-demand`; short `--device-tracer-level` only on
    `start-continuous-profiling`; no `--duration` on `snapshot`; no `--targets`
    on `stop-continuous-profiling`).
-   [ ] Post-capture `profiler-session describe` and `list` verified (or
    previewed) terminal `state`, `storageFolderUri`, `dashboardUri`, and the
    Cloud Console link.

**Cleanup and Teardown (ONLY after explicit user confirmation):** Standard
[Cloud Storage pricing](https://cloud.google.com/storage/pricing) applies to
saved traces. Stop an active sweep only on request (`stop-continuous-profiling`
in Step 2). Delete a saved profile only after explicit user confirmation,
warning that deleting a saved profile's Cloud Storage artifacts permanently
breaks `dashboardUri` playback and **NEVER** passing a bucket root
(`gs://{bucket}/`) or wildcards to `gcloud storage rm -r`: validate
`{project_id}`, `{storage_folder_uri}`, `{region}`, `{run_id}`, and
`{session_id}` against the allowlists in
[REST Escape Hatches](references/tracer-levels.md) first, delete
`{storage_folder_uri}` with single quotes, then remove the `ProfilerSession`
entry with the REST `DELETE` escape hatch (`gcloud` has no `profiler-session
delete` command):
```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
gcloud storage rm -r --project='{project_id}' -- '{storage_folder_uri}'
```

Hand off out-of-scope requests:

| User Need | Target Skill or Reference | Identifiers to Pass |
| :--- | :--- | :--- |
| Diagnose run failures, hangs, slowdowns, monitored events, or automated `/analysis` reports | Transition directly to `mldiagnostics-run-analysis` (or consult [GKE Workload Monitoring](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)) | `{run_id}`, `{region}`, `{project_id}`, optional `storageFolderUri`, `dashboardUri` |
| Analyze deep HLO ops, roofline, memory, or raw trace timelines | Open `dashboardUri` in managed XProf UI and consult [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md) | `dashboardUri`, `storageFolderUri` |
| Import existing Cloud Storage or local `.xplane.pb` traces | Transition directly to `mldiagnostics-byo-profile` (see also [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md) and [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md)) | `{project_id}`, `{region}`, trace path |
| Locate `{run_id}` from a GKE JobSet, Slurm job ID, or VM | Hand off to `mldiagnostics-mlrun-discovery` (explicitly naming the skill rather than emitting `machine-learning-run list` inside live capture) | `{project_id}`, `{region}`, workload name or job ID |
| Install daemons, enable APIs, or fix node/cluster IAM | Transition directly to `mldiagnostics-infra-setup` | `{project_id}`, target orchestrator |
| Edit Python training code or framework SDK calls | [ML Diagnostics SDK guide](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/sdk.md) | Framework and XProf server port finding |

## Official Documentation

-   [ML Diagnostics overview](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/overview.md)
-   [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
-   [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md)
-   [ML Diagnostics SDK guide](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/sdk.md)
-   [GKE Workload Monitoring](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)
-   [Google Cloud locations](https://cloud.google.com/about/locations)
-   [Cloud Storage pricing](https://cloud.google.com/storage/pricing)
