---
name: mldiagnostics-mlrun-discovery
description: "Discover and inspect Google Cloud ML Diagnostics `MachineLearningRun` inventories, orchestrator workload mappings, profiler targets, and captured profiler sessions using the **Cluster Director API** ("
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
  upstream_path: skills/cloud/mldiagnostics-mlrun-discovery/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Discover Google Cloud ML Diagnostics Runs

Discover and inspect Google Cloud ML Diagnostics `MachineLearningRun`
inventories, orchestrator workload mappings, profiler targets, and captured
profiler sessions using the **Cluster Director API**
(`hypercomputecluster.googleapis.com`).

**Scope boundary:** This skill handles only read-only run discovery and
inspection. When a discovered run has `runPhase == FAILED` or non-empty
`errorDetails`, finish the discovery report first (surfacing `run_id`,
`runPhase`, verbatim `errorDetails`, `artifacts.gcsPath`, and
`workloadDetails`), explicitly state that root-cause diagnosis is out of scope
for `mldiagnostics-mlrun-discovery`, and hand off to
`mldiagnostics-run-analysis`—**NEVER** execute or prescribe
`monitored-events list`/`describe`, `/analysis` requests, or delete commands
inside this discovery skill.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

Verify these prerequisites before running discovery commands:

1.  **Google Cloud CLI (`gcloud`) with `alpha` component (Cloud SDK
    `594.0.0+`):** Verify availability non-interactively without triggering an
    auto-install:

    ```bash
    CLOUDSDK_CORE_DISABLE_PROMPTS=0 gcloud alpha mldiagnostics --help </dev/null
    ```

    This flag combination prevents silent `alpha` auto-install when
    `CLOUDSDK_CORE_DISABLE_PROMPTS=1` and avoids TTY prompt hangs.
    -   **Explicit confirmation before installing:** **NEVER** install `gcloud`
        or run `gcloud components install alpha` autonomously. If `gcloud` or
        the `alpha` component is missing, then inform the user, ask for explicit
        confirmation, and stop to wait for consent before running
        `gcloud components install alpha --quiet` (if `gcloud` was installed by
        using a system package manager such as APT or DNF, then use the system
        package manager instead; for full installation flows, defer to the
        `gcloud` skill or the
        [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
    -   **Missing-CLI behavior:** If `gcloud` or the `alpha` component remains
        unavailable (for example, the user declines installation or host
        mutation is disallowed), then **do not use this skill to execute live
        discovery**; report the missing prerequisite and stop. When the user
        asks for commands, show the exact commands they can run manually in
        another environment (such as Cloud Shell).
2.  **Authentication, project, billing, and APIs:** For login, Application
    Default Credentials (ADC), or service account impersonation flows, defer to
    the `gcloud` and `google-cloud-recipe-auth` skills (prefer `gcloud auth
    login`, `gcloud auth application-default login`, or service account
    impersonation over downloaded JSON keys). Pass an alphanumeric
    `--project={project_id}` (not a numeric project number) on every command
    rather than mutating global workstation config, and check regional
    availability at [Google Cloud locations](https://cloud.google.com/about/locations).
    Confirm an active billing account and enable the **Cluster Director API**
    only if a discovery command fails with `SERVICE_DISABLED` (after explicit
    user confirmation):
    ```bash
    gcloud services enable hypercomputecluster.googleapis.com --project={project_id}
    ```
    Append `</dev/null` to read-only `gcloud alpha mldiagnostics` commands so
    `gcloud` fails fast instead of blocking on an interactive API-enablement
    prompt (`Would you like to enable and retry ... (y/N)?`) on unconfigured
    projects where `hypercomputecluster.googleapis.com` is disabled, ensuring a
    clean handoff to `mldiagnostics-infra-setup`.
3.  **IAM permissions (check access first):** Run the read-only discovery
    command first. Do **not** proactively assign IAM roles if the caller already
    has access. Only if the API returns `PERMISSION_DENIED`, then recommend
    granting **`roles/hypercomputecluster.editor`** on `{project_id}`.

## Workflow

Execute the steps below in order using concrete runtime values:

-   **Required context:** `{project_id}` and `{region}` (resolved in Step 1 from
    user input or the target orchestrator resource, such as a GKE cluster,
    Cluster Director Slurm cluster, or Compute Engine VM zone, and passed with
    `--location={region}`).
-   **Optional `{run_id}`:** If the user already supplies an ML run ID, then
    skip Step 2 and proceed directly to Step 3.
-   **Optional workload identifier:** If the user supplies a workload name or
    job ID (GKE Job/JobSet name, Slurm job ID or job name, Compute Engine /
    Custom workload name, or `displayName`), then use Step 2 filtered discovery.
-   **Default (neither supplied):** List the 50 most recently updated runs
    (`updateTime DESC`) with Step 2's fast 1-RPC listing.

### Step 1: Resolve and Normalize the Region

1.  **Derive `{region}` and strip compute zone suffixes:** Take `{region}` from
    the user's input or from the relevant orchestrator resource (GKE cluster
    location, Cluster Director Slurm cluster location, or Compute Engine VM
    zone). The Cluster Director API accepts regions only and rejects compute
    zones (for example, normalize `europe-west4-a` to `europe-west4`).
2.  **Follow the strict explicit-region rule:**
    -   If the user supplied an **explicit region/zone** or identified a
        cluster/VM in a specific location, then query **only** that normalized
        region. **NEVER** silently fall back to `us-central1` on zero results,
        because masking an empty region can return unrelated runs from another
        location.
    -   Only when neither a location nor a cluster/VM resource was supplied,
        check `gcloud config get compute/region` (defaulting to `us-central1`
        and retrying `us-central1` on zero results only for unlocated standalone
        SDK runs).

### Step 2: Discover and Map the `MachineLearningRun`

*(Skip Step 2 if the user already provided `{run_id}`.)*

1.  **Default fast listing (1 RPC):**
    The API already sorts runs by `updateTime DESC`. Omit `--sort-by` on
    default listings because passing `--sort-by` or `--filter` causes `gcloud`
    to paginate through all runs client-side instead of returning a single page:

    ```bash
    CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:mldiagnostics-mlrun-discovery)" \
    gcloud alpha mldiagnostics machine-learning-run list \
      --location={region} \
      --project={project_id} \
      --page-size=50 \
      --limit=50 \
      --format=json </dev/null
    ```

2.  **Filtered discovery (`--page-size=50` with `--limit=25`):**
    `gcloud alpha mldiagnostics machine-learning-run list` evaluates `--filter`
    **client-side** over a backend default page size of `10`. Pair `--filter`
    with `--page-size=50` and `--limit=25` to keep page sizes bounded while
    reducing round-trips relative to the default of `10`. For very large
    projects (`>= 2,000` runs), use the server-side REST escape hatch
    documented in [Filter Syntax and Pagination](references/filter-syntax.md).

