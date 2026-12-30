---
name: mldiagnostics-byo-profile
description: "Register existing standalone `.xplane.pb` XProf trace files from **Cloud Storage** (zero-copy preferred) or **local disk** into managed Cloud XProf as read-only `MachineLearningRun` records (`list_exi"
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
  upstream_path: skills/cloud/mldiagnostics-byo-profile/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Import Bring-Your-Own (BYO) Profiles into Google Cloud ML Diagnostics

Register existing standalone `.xplane.pb` XProf trace files from **Cloud
Storage** (zero-copy preferred) or **local disk** into managed Cloud XProf as
read-only `MachineLearningRun` records (`list_existing_sessions_only=true`,
`KIND_SCANNED`) using the **Cluster Director API**
(`hypercomputecluster.googleapis.com`).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Scope Boundaries

This skill (`mldiagnostics-byo-profile`) covers **only** importing existing
standalone `.xplane.pb` traces into managed Cloud XProf as read-only BYO runs
(`list_existing_sessions_only=true`), staging local or bucket-root traces when
required, diagnosing GCS scanning / P4SA / provisioning edge cases, and tearing
down imported BYO runs. Decline out-of-scope requests directly:

-   **Live on-demand, continuous, or snapshot profile capture:** Out of scope —
    BYO runs are created in `COMPLETED` phase and reject live capture with
    `FAILED_PRECONDITION`. Transition directly to
    `mldiagnostics-profile-capture` for live profiling on active workloads.
-   **Run-failure, hang, slowdown, `MonitoredEvent`, or automated `/analysis`
    diagnosis:** Out of scope — if `{run_id}` is not yet known, transition to
    `mldiagnostics-mlrun-discovery` first; otherwise transition directly to
    `mldiagnostics-run-analysis` with `{project_id}`, `{region}`, and `{run_id}`
    (plus optional post-import `storageFolderUri` and `dashboardUri` if already
    known).
-   **Deep HLO, roofline, memory, or trace bottleneck analysis:** Out of scope —
    direct the user to open `dashboardUri` in Cloud XProf or use an XProf trace
    analysis workflow.
-   **Discovering or inspecting existing training runs:** Transition directly to
    `mldiagnostics-mlrun-discovery`.
-   **Project, IAM, Log Analytics, or cluster/VM daemon onboarding:** Transition
    directly to `mldiagnostics-infra-setup`.

## Prerequisites

Verify these prerequisites before importing traces:

1.  **Google Cloud CLI (`gcloud`) with `alpha` component (Cloud SDK
    `594.0.0+`):** Probe availability non-interactively without triggering an
    auto-install:

    ```bash
    CLOUDSDK_CORE_DISABLE_PROMPTS=0 gcloud alpha mldiagnostics --help </dev/null
    ```

    This flag combination prevents silent `alpha` auto-install when
    `CLOUDSDK_CORE_DISABLE_PROMPTS=1` and avoids TTY prompt hangs.
    -   **Explicit confirmation and immediate stop when missing:** **NEVER**
        install `gcloud` or run `gcloud components install alpha` autonomously.
        If `gcloud` or the `alpha` component is missing, **STOP immediately**
        before running `gcloud storage ls`, reading further references, or
        executing any workflow steps:
        1.  Report that `gcloud` or the `alpha` component is missing.
        2.  Ask the user for **explicit confirmation** before running
            `gcloud components install alpha --quiet`, explicitly noting that
            if `gcloud` was installed via a system package manager (such as APT
            or DNF), the `alpha` component must be installed through that
            package manager instead (for full installation flows, defer to the
            `gcloud` skill or the
            [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
        3.  **Do NOT** proactively recommend IAM role bindings (such as
            `roles/hypercomputecluster.editor`, `roles/storage.bucketViewer`, or
            `roles/storage.objectUser`) or fabricate run/session results when
            the CLI check failed before reaching the API.
        4.  If the user asks for copy-pasteable commands to run in another
            environment (such as Cloud Shell), show those commands without
            executing live import steps.
2.  **Launch stage and API/CLI track:** The `MachineLearningRun` and
    `ProfilerSession` API (`hypercomputecluster.googleapis.com/v1alpha`) and CLI
    (`gcloud alpha mldiagnostics`) currently require the `alpha` track.
3.  **Authentication, project, region, billing, API, and IAM:**
    -   For authentication (`gcloud auth login`,
        `gcloud auth application-default login`, or service account
        impersonation over downloaded JSON keys), defer to the `gcloud` and
        `google-cloud-recipe-auth` skills.
    -   Pass an alphanumeric `--project={project_id}` (never a numeric project
        number) and a regional `--location={region}` (never a compute zone;
        normalize zones such as `europe-west4-a` to `europe-west4`, and never
        silently fall back to `us-central1` when an explicit location was
        supplied). When no region is supplied, recommend `us-central1` and link
        [Google Cloud locations](https://cloud.google.com/about/locations).
    -   Confirm an active billing account is attached to `{project_id}`.
    -   Only if a command fails with `SERVICE_DISABLED`, ask explicit user
        confirmation before running:

        ```bash
        gcloud services enable hypercomputecluster.googleapis.com --project={project_id}
        ```

    -   Run read-only validation commands before recommending IAM changes. Only
        if run or session operations return `PERMISSION_DENIED`:
        -   Caller identity needs **`roles/hypercomputecluster.editor`** on
            `{project_id}`.
        -   For `storage.buckets.get` or cross-project / restricted bucket
            access errors, the target project's Hypercompute Cluster service
            agent
            (`service-{project_number}@gcp-sa-hypercomputecluster.iam.gserviceaccount.com`)
            needs **`roles/storage.bucketViewer`** and
            **`roles/storage.objectUser`** on the trace bucket (see
            [GCS Scanned Layout and Edge Cases](references/gcs-scanned-layout.md)).

## Workflow

Execute these steps in strict order. Load
[GCS Scanned Layout and Edge Cases](references/gcs-scanned-layout.md) whenever
diagnosing empty session lists, bucket-root files, multi-host layout collisions,
cross-project P4SA permissions, or `STATE_PROVISIONING` delays.

### Step 1: Inspect Source and Choose Zero-Copy Direct GCS vs. Staging

Always prefer **zero-copy direct GCS scanning** when `.xplane.pb` files already
live under a subdirectory prefix in an accessible Cloud Storage bucket:

1.  **Zero-copy direct GCS (DEFAULT — NEVER copy or run
    `stage_byo_profile.sh`):** If the traces are already at
    `gs://{bucket}/{narrow_prefix}` (at least one subdirectory below the bucket
    root) and accessible to the project's Hypercompute service agent, validate
    `.xplane.pb` presence read-only:

    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-byo-profile)" \
    gcloud storage ls -r "gs://{bucket}/{narrow_prefix}/**.xplane.pb" \
      --project={project_id}
    ```

    -   Pass the **narrowest** GCS prefix that holds the desired session
        folders. Scanning a huge bucket root or broad parent prefix can hit the
        backend's 30-second GCS listing timeout (`DeadlineExceeded`), which
        silently returns an empty session list (`[]`).
