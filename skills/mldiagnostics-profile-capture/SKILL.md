---
name: mldiagnostics-profile-capture
description: "Trigger and troubleshoot live XProf profile captures (`on-demand`, Preview `continuous` sweeps, `snapshot`, and user-requested sweep stop) on active Google Cloud ML Diagnostics runs across **GKE**, **"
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
  upstream_path: skills/cloud/mldiagnostics-profile-capture/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Capture Live Google Cloud ML Diagnostics Profiles

Trigger and troubleshoot live XProf profile captures (`on-demand`, Preview
`continuous` sweeps, `snapshot`, and user-requested sweep stop) on active
Google Cloud ML Diagnostics runs across **GKE**, **Slurm (Cluster Director)**,
and **Compute Engine / Custom** workloads using the **Cluster Director API**
(`hypercomputecluster.googleapis.com`).

**Scope boundary:** This skill handles only live `on-demand`, `continuous`, and
`snapshot` captures on active runs with a known `{run_id}`. If `{run_id}` is
unknown, do not guess it or run `machine-learning-run list` inside this skill;
explicitly name and route run discovery to `mldiagnostics-mlrun-discovery`
(passing `{project_id}`, `{region}`, and the workload name or job ID), ask in
one bundled prompt for the resolved `{run_id}` (and optional target IDs or
tracer overrides), and state that once `{run_id}` is provided,
`mldiagnostics-profile-capture` will run read-only `machine-learning-run
describe` and `profiler-target list` pre-flight checks before requesting capture
confirmation. If asked to upload local `.xplane.pb` files into a BYO run,
analyze deep HLO or step-time trace bottlenecks, or diagnose run failures and
monitored events, then decline out of scope immediately (without reading local
files), state this live-capture-only scope, and route to the matching Step 4
target (`mldiagnostics-byo-profile` for BYO imports, managed XProf UI /
`xprof.md` for deep HLO/trace drill-downs, or `mldiagnostics-run-analysis` for
run-failure, monitored-event, and automated `/analysis` triage; never link local
repository files).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

1.  **Google Cloud CLI (`gcloud` `594.0.0+` with `alpha`):** Verify
    availability non-interactively without triggering an auto-install:

    ```bash
    CLOUDSDK_CORE_DISABLE_PROMPTS=0 gcloud alpha mldiagnostics --help </dev/null
    ```

    This flag combination prevents silent `alpha` auto-install when
    `CLOUDSDK_CORE_DISABLE_PROMPTS=1` and avoids TTY prompt hangs.
    -   **Explicit confirmation before installing:** **NEVER** install `gcloud`
        or `alpha` autonomously because host tool changes require user consent.
        If `gcloud` or `alpha` is missing, then report that `alpha` is missing,
        mention the APT or DNF system package manager caveat, include
        [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md),
        ask for explicit confirmation, and stop before running
        `gcloud components install alpha --quiet` (defer full installation flows
        to the `gcloud` skill).
    -   **Missing-CLI behavior:** If `gcloud` or `alpha` remains unavailable,
        then **do not execute live capture commands**; report the missing
        prerequisite and stop. When the user asks for commands, show
        copy-pasteable commands (omitting attribution tags) for another
        environment such as Cloud Shell.
2.  **Authentication, project, region, billing, and APIs:** Defer login,
    Application Default Credentials (ADC), or service account impersonation to
    the `gcloud` and `google-cloud-recipe-auth` skills (prefer `gcloud auth
    login`, `gcloud auth application-default login`, or impersonation over
    downloaded JSON keys). Pass an alphanumeric `--project={project_id}` (never
    a numeric project number) and a regional `--location={region}` (normalize
    zones such as `us-central1-a` to `us-central1`; never silently fall back to
    `us-central1` when the user specifies a location, and suggest `us-central1`
    only when no location exists). Check regional availability at
    [Google Cloud locations](https://cloud.google.com/about/locations). Confirm
    an active billing account; enable the API only if a call fails with
    `SERVICE_DISABLED` and only after explicit user confirmation:
    ```bash
    gcloud services enable hypercomputecluster.googleapis.com --project={project_id}
    ```
    Append `</dev/null` to read-only `gcloud alpha mldiagnostics` commands so
    `gcloud` fails fast instead of blocking on an interactive API-enablement
    prompt (`Would you like to enable and retry ... (y/N)?`) on unconfigured
    projects where `hypercomputecluster.googleapis.com` is disabled, ensuring a
    clean handoff to `mldiagnostics-infra-setup`.
3.  **IAM permissions (check access first):** Run the read-only Step 1
    pre-flight first without binding IAM roles proactively. Only if an API call
    returns `PERMISSION_DENIED`, then recommend granting
    **`roles/hypercomputecluster.editor`** on `{project_id}`.
4.  **Launch stage and framework constraints:** Live `on-demand` profiling on
    GKE TPU JAX is **GA**; Slurm, Compute Engine / Custom, TorchTPU, and
    **Continuous Profiling** (`start-continuous-profiling`,
    `stop-continuous-profiling`, and `capture --kind=snapshot`) are in
    **Preview**. Continuous profiling requires `libtpu >= 0.0.43`,
    `jax >= 0.11.0`, and the ML Diagnostics node daemon, supports JAX, vLLM, and
    Tunix, and does **not** support TorchTPU.

## Workflow

Execute these steps in order using concrete runtime values.

### Step 1: Run Mandatory Read-Only Pre-Flight Checks

If `{project_id}`, `{region}`, or `{run_id}` is missing, then do not guess
identifiers or emit `machine-learning-run list` inside this skill: explicitly
name and route `{run_id}` lookup from a GKE JobSet, Slurm job ID, or VM name to
`mldiagnostics-mlrun-discovery` (passing `{project_id}`, `{region}`, and the
workload name or job ID), ask in one bundled prompt for the missing identifiers
(plus any target or tracer overrides), and note that once `{run_id}` is
provided, `mldiagnostics-profile-capture` will run read-only
`machine-learning-run describe` and `profiler-target list` pre-flight checks
before requesting capture confirmation.

After resolving identifiers, run both read-only pre-flight commands before
proposing any capture or sweep mutation:

```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
gcloud alpha mldiagnostics machine-learning-run describe {run_id} \
  --location={region} --project={project_id} --format=json </dev/null

CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-profile-capture)" \
gcloud alpha mldiagnostics profiler-target list \
  --machine-learning-run={run_id} --location={region} --project={project_id} --format=json </dev/null
```

Validate all six conditions before proceeding:

1.  **`runPhase == "ACTIVE"`:** Reject `COMPLETED` or `FAILED` runs
    (bring-your-own (BYO) runs remain `COMPLETED` and reject live captures).
2.  **`labels.metric_only_run != "true"`:** Metric-only runs reject profiler
    sessions (`INVALID_ARGUMENT: metric only run does not support profiler
    session creation`).
3.  **`tools[]` includes `xprof`:** Where automatic XProf provisioning is not
    enabled, missing `xprof` fails with `INVALID_ARGUMENT: Xprof tool is not
    enabled for run`; see
    [Capture Troubleshooting](references/capture-troubleshooting.md).
