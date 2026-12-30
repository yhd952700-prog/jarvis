---
name: mldiagnostics-run-analysis
description: "Diagnose failures, hangs, performance regressions, and automated XProf profile analysis reports for Google Cloud ML Diagnostics `MachineLearningRuns` across **Google Kubernetes Engine (GKE)**, **Slurm"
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
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/mldiagnostics-run-analysis/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Analyze Google Cloud ML Diagnostics Runs

Diagnose failures, hangs, performance regressions, and automated XProf profile
analysis reports for Google Cloud ML Diagnostics `MachineLearningRuns` across
**Google Kubernetes Engine (GKE)**, **Slurm (Cluster Director)**, and
**Compute Engine / Custom** workloads using the **Cluster Director API**
(`hypercomputecluster.googleapis.com`).

## Scope Boundaries

This skill analyzes a known `{run_id}` using monitored events, optional
user-triggered `ON_DEMAND_ANALYSIS`, and automated profile `/analysis` reports.
If asked to perform an out-of-scope task, then decline immediately without
running unrelated commands and route cleanly:

-   **Unknown `{run_id}` or workload-to-run search:** Route to `mldiagnostics-mlrun-discovery`.
-   **Live XProf profile capture or continuous sweeps:** Route to `mldiagnostics-profile-capture` ([Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof)).
-   **Standalone local or Cloud Storage `.xplane.pb` trace import:** Route to `mldiagnostics-byo-profile` ([ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)).
-   **Cluster, daemon, or API/IAM onboarding:** Route to `mldiagnostics-infra-setup`.
-   **Raw trace timeline or HLO drill-down:** Route to Managed XProf UI
    (`dashboardUri`, `storageFolderUri`) or optional external
    [OpenXLA XProf repository](https://github.com/openxla/xprof)
    (if installed; not bundled in `google/skills`).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in [Usage Attribution](references/attribution.md).

## Prerequisites

1.  **Google Cloud CLI (`gcloud` `596.0.0+` with `alpha`):** Verify availability
    non-interactively without triggering an auto-install:

    ```bash
    CLOUDSDK_CORE_DISABLE_PROMPTS=0 gcloud alpha mldiagnostics --help </dev/null
    ```

    This flag combination prevents silent `alpha` auto-install and avoids TTY
    prompt hangs.
    -   **Explicit confirmation before installing:** **NEVER** install `gcloud`
        or `alpha` autonomously. If `gcloud` or `alpha` is missing, then report
        that `gcloud` or `alpha` is missing, note the APT or DNF package manager
        caveat, link the
        [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md),
        ask for explicit confirmation before running
        `gcloud components install alpha --quiet`, and stop (defer full setup to
        the `gcloud` skill).
    -   **Missing-CLI fallback:** If `gcloud` or `alpha` remains unavailable,
        then do not run live commands; provide copy-pasteable commands (omitting
        attribution tags) for another environment such as Cloud Shell and stop.
2.  **Authentication:** Defer full login setup to `gcloud` and
    `google-cloud-recipe-auth`. Authenticate with `gcloud auth login` (user
    CLI), `gcloud auth application-default login` (ADC), or service account
    impersonation and `GOOGLE_APPLICATION_CREDENTIALS`.
3.  **Project and region selection:** Pass an alphanumeric
    `--project={project_id}` per command rather than mutating global config
    (users can set a default with `gcloud config set project {project_id}`).
    Pass a regional `--location={region}` (normalize compute zones such as
    `us-central1-a` to `us-central1`). Never silently fall back to `us-central1`
    when the user specifies a location; suggest `us-central1` only when no
    location is given (users can also configure
    `gcloud config set compute/region {region}`). Check availability at
    [Google Cloud locations](https://cloud.google.com/about/locations).
4.  **Billing, API enablement, and least-privilege IAM:** An active billing
    account is required (see [Google Cloud pricing](https://cloud.google.com/pricing)
    and [Cloud Storage pricing](https://cloud.google.com/storage/pricing)). Only
    if a call fails with `SERVICE_DISABLED`, then request explicit user
    confirmation before running:

    ```bash
    gcloud services enable hypercomputecluster.googleapis.com --project={project_id}
    ```

    Append `</dev/null` to read-only `gcloud alpha mldiagnostics` commands so
    `gcloud` fails fast instead of blocking on an interactive API-enablement
    prompt (`Would you like to enable and retry ... (y/N)?`) on unconfigured
    projects where `hypercomputecluster.googleapis.com` is disabled, ensuring a
    clean handoff to `mldiagnostics-infra-setup`.

    Check read access first before recommending IAM roles:
    -   **`roles/hypercomputecluster.viewer`:** Read-only access (including
        `hypercomputecluster.locations.analysis` and `monitoredEvents.get`/
        `list`; `hypercomputecluster.machineLearningRuns.analysis` is
        deprecated). Limited to allowlisted preview projects; use
        **`roles/hypercomputecluster.editor`** as the publicly available
        default.
    -   **`roles/hypercomputecluster.editor`:** Unrestricted public default;
        adds `hypercomputecluster.monitoredEvents.create` and
        `hypercomputecluster.monitoredEvents.delete`.
5.  **Preview gating:** Automated profile analysis (requiring the `xprof`
    tool) is in **Preview**.

## Workflow

Execute these four steps in order using concrete runtime values.

### Step 1: Verify Run Context and Optional User-Triggered `ON_DEMAND_ANALYSIS`

If `{project_id}` or `{region}` is missing, then ask for all missing inputs in
one bundled prompt (normalizing any compute zone to its region). If `{run_id}`
is unknown, then hand off discovery to `mldiagnostics-mlrun-discovery`.

Run the attributed read-only baseline check:

```bash
gcloud alpha mldiagnostics machine-learning-run describe {run_id} \
  --location={region} --project={project_id} --format=json </dev/null
```

Extract `runPhase`, `orchestrator`, `errorDetails`, `createTime`, `endTime`
(ignore the `"0001-01-01T00:00:00Z"` sentinel on `ACTIVE` runs), `tools[]`,
`workloadDetails`, and `artifacts.gcsPath`.

If the user asks to run an on-demand check (`performance` or `slice-health`),
then read
[On-Demand Analysis and Monitored Events](references/on-demand-analysis-and-events.md).

1.  Verify `orchestrator == "GKE"` and a full `workloadDetails.gke.cluster` path
    (`projects/.../locations/.../clusters/...`). For `SLURM`, `CUSTOM`, BYO
    runs, or bare cluster names lacking a full path, decline
    `monitored-events create` (explaining it supports GKE workloads with full
    cluster metadata only and rejects other runs with `FAILED_PRECONDITION`) and
    proceed directly to Step 2.
2.  `performance` (`PERFORMANCE`) evaluates `ACTIVE` runs at request time and
    anchors `COMPLETED` or `FAILED` runs at `run.endTime` (for a limited time
    after the run ends). `slice-health` (`SLICE_HEALTH`) always checks slices as
    they are when the analysis runs and currently supports only running TPU7x
    workloads (deleted slices, TPU v6e, and GPU return `NOT_DETECTED`).
3.  **Explicit confirmation gate:** Present the exact command, `{run_id}`,
    `{analyzer_type}` (`performance` or `slice-health`), DNS-safe
    `{monitored_event_id}` (`[a-z]([-a-z0-9]{0,61}[a-z0-9])?`, such as
