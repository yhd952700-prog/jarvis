---
name: mldiagnostics-infra-setup
description: "Audit and configure Google Cloud project prerequisites and node-level ML Diagnostics daemons across **GKE Standard**, **Slurm (Cluster Director and self-managed)**, and **Compute Engine / Custom** env"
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
  upstream_path: skills/cloud/mldiagnostics-infra-setup/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Set Up Google Cloud ML Diagnostics Infrastructure

Audit and configure Google Cloud project prerequisites and node-level ML
Diagnostics daemons across **GKE Standard**, **Slurm (Cluster Director and
self-managed)**, and **Compute Engine / Custom** environments using the
**Cluster Director API** (`hypercomputecluster.googleapis.com`).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

1.  **CLI tools (`gcloud` `594.0.0+` with `alpha`, plus `kubectl` for GKE):**
    -   Verify `gcloud alpha mldiagnostics` (with prompts enabled and
        `</dev/null` to prevent silent `alpha` auto-install when
        `CLOUDSDK_CORE_DISABLE_PROMPTS=1` and avoid TTY prompt hangs), and
        `kubectl version --client` when targeting GKE:

        ```bash
        CLOUDSDK_CORE_DISABLE_PROMPTS=0 gcloud alpha mldiagnostics --help </dev/null
        ```
    -   **Explicit confirmation before installing:** **NEVER** install `gcloud`,
        `gcloud components install alpha`, or `kubectl` autonomously. If a
        required CLI or component is missing, then inform the user, ask for
        explicit confirmation, and stop to wait for consent before running
        `gcloud components install alpha --quiet` (if `gcloud` was installed by
        using a system package manager such as APT or DNF, then use the system
        package manager instead; for full installation flows, defer to the
        `gcloud` skill or the
        [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
    -   **Missing-CLI behavior:** If required CLIs remain unavailable (for
        example, the user declines installation or host mutation is disallowed),
        then **do not execute live audit or setup commands**; report the missing
        prerequisite and stop. When the user asks for commands, show the exact
        commands they can run manually in another environment (such as Cloud
        Shell).
2.  **Launch stage and API/CLI track:**
    -   Google Cloud ML Diagnostics is **GA** for JAX workloads on GKE TPUs
        (support for Slurm, self-managed Kubernetes, Compute Engine / Custom
        VMs, and frameworks such as TorchTPU, vLLM, and Tunix is in
        **Preview**). The `MachineLearningRun` API
        (`hypercomputecluster.googleapis.com/v1alpha`) and CLI
        (`gcloud alpha mldiagnostics`) have not yet graduated to `v1` / GA
        track, so `gcloud` currently requires the `alpha` component.
    -   The standalone ML Diagnostics daemon (`mldiagnostics-daemon`) is in
        **Preview** and enables on-demand profiling, continuous profiling, and
        automatic profile capture across GKE, Slurm, and Compute Engine / Custom
        nodes (project allowlisting may be required during Preview).
    -   On GKE `1.36.4-gke.1247000+`, automatic Workload Monitoring and system
        metrics (`Job`/`JobSet`) work out of the box with no cluster setup
        beyond project APIs and IAM. On GKE Standard clusters later than
        `1.35.0-gke.3065000`, `gcloud beta container clusters create` or
        `update` with `--enable-managed-mldiagnostics` provides the managed Beta
        operator and webhook add-on (which coexists with the DaemonSet); earlier
        GKE versions and self-managed Kubernetes use manual Helm charts.
3.  **Authentication, project, and location context:**
    -   For login, Application Default Credentials (ADC), or service account
        impersonation flows, defer to the `gcloud` and
        `google-cloud-recipe-auth` skills (prefer `gcloud auth login`,
        `gcloud auth application-default login`, or service account
        impersonation over downloaded JSON keys).
    -   Pass an alphanumeric `--project={project_id}` (never a numeric project
        number) and derive `{region}` / `{cluster_location}` from user input or
        the target orchestrator resource (GKE cluster, Cluster Director Slurm
        cluster, or Compute Engine VM zone) on each command rather than mutating
        global `gcloud config` defaults. Check regional availability at
        [Google Cloud locations](https://cloud.google.com/about/locations); if
        provisioning a new cluster or VM before one exists, then suggest
        `us-central1` as a default region.
    -   Confirm an active Google Cloud billing account is attached to
        `{project_id}` (audited automatically in Step 1).

## Workflow

Execute the steps below in strict order. Replace `{project_id}`, `{region}`,
`{cluster_location}`, `{gsa_email}`, and `{cluster}` with concrete values.

### Step 1: Run the Read-Only Prerequisite Audit First

**ALWAYS** audit current project state before proposing any mutation so you
apply only the missing prerequisites:

```bash
bash scripts/verify_mldiagnostics_prereqs.sh \
  --project {project_id} \
  --orchestrator {gke|slurm|custom} \
  --gsa {gsa_email}
```

Pass `--no-attribution` if the user opted out of usage attribution. Interpret
the structured JSON output on stdout (diagnostics appear on stderr):

-   **Exit `0` (`READY`):** All audited prerequisites are satisfied. Proceed to
    Step 4 if the node daemon still needs deployment.
-   **Exit `1`:** Invalid flag, numeric/missing project ID, or missing
    `gcloud`/`alpha` CLI. Fix the environment prerequisite before continuing.
-   **Exit `2` (`ACTION_REQUIRED` or `INCOMPLETE_PERMISSIONS`):**
    -   Inspect `missing[]` for definitively absent APIs, billing, `_Default`
        **Observability Analytics** (*Log Analytics*), `kubectl`, or GSA IAM
        roles.
    -   Inspect `unverified[]` when any check returns `"unknown"` (for example,
        when a prerequisite API such as `logging.googleapis.com` is disabled, on
        caller `PERMISSION_DENIED`, or on credential/network errors); read the
        stderr diagnostics to distinguish disabled APIs from missing caller
        permissions rather than assuming a feature is disabled.
    -   Note that project-level IAM inspection matches only direct unconditional
        project bindings (not basic roles like `roles/owner`/`roles/editor`,
        custom roles, or bindings inherited from an organization, folder, or
        bucket policy); confirm those grants with the user before adding
        duplicate project bindings.

### Step 2: Obtain Explicit Human Approval Before Any Mutation

**NEVER** enable APIs, add IAM bindings, upgrade `_Default` Observability
Analytics (*Log Analytics*), apply Kubernetes manifests or namespace labels,
modify Slurm prologs, or deploy VM startup scripts / OS policies without first
presenting the exact commands and obtaining explicit user confirmation, because
these changes alter project security posture, billing surface, or cluster
scheduling (and the `_Default` analytics upgrade is irreversible). Even when
answering a "how do I onboard" question, explicitly request confirmation before
executing any mutating command (`gcloud`, `kubectl apply`, `helm install`) and
include the relevant teardown commands from `## Cost Awareness and Teardown`.

### Step 3: Apply Missing Project Prerequisites (APIs, IAM, Observability Analytics)

