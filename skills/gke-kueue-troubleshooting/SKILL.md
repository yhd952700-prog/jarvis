---
name: gke-kueue-troubleshooting
description: "Diagnose a GKE batch or AI workload (Job, JobSet, LeaderWorkerSet, RayJob, Kubeflow training jobs, or plain Pods) that is pending, suspended, stuck, evicted or misconfigured when Kueue manages it - from a live GKE cluster, a support bundle or exported controller/audit logs. Load it as soon as the in"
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
  upstream_path: skills/cloud/gke-kueue-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# GKE Kueue troubleshooting

> **Read-only rule:** Run read-only diagnostic commands only. Never drain,
> delete, or re-create nodes, or run `kubectl patch/apply/edit/delete` or any
> other command that changes the cluster. When exporting logs for
> `trace_logs.py`, run only read-only log queries scoped to the target cluster,
> `kueue-system`, Kubernetes Event logs, Admin Activity audit logs, and the
> incident time window as described in
> [Log sources](references/log-sources.md) and
> [View GKE logs](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/view-logs.md).
> Give the user any fix (remediation YAML, commands, or linked documentation
> steps) to apply themselves in the final `### Diagnostic Summary`.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

- **Tools and cluster access**: Python 3.10+ with `PyYAML` (all diagnostic
  scripts live in `scripts/` next to this file and require no cloud SDKs); if
  `python3 -c "import yaml"` fails, ask the user for approval before running
  `python3 -m pip install "PyYAML>=6,<7"`, and if the user declines or `pip`
  fails, stop and tell the user that the scripts require `PyYAML`. In `live`
  mode, follow "Before you begin" in
  [Deploy a batch system using Kueue](https://docs.cloud.google.com/kubernetes-engine/docs/tutorials/kueue-intro.md)
  to initialize `gcloud` and select the target project, and follow
  [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md)
  to configure cluster credentials (`offline_data` and `logs_archive` read local
  files only).
- **Cloud Billing and APIs**: For `live` cluster inspection or Cloud Logging
  exports, ensure the project has an active Cloud Billing account and the Google
  Kubernetes Engine API (`container.googleapis.com`) and Cloud Logging API
  (`logging.googleapis.com`) are enabled.
- **Required IAM roles**: Per
  [Google Kubernetes Engine roles and permissions](https://docs.cloud.google.com/iam/docs/roles-permissions/container.md),
  `live` cluster resource reads require Kubernetes Engine Viewer
  (`roles/container.viewer`), and reading controller pod logs via `kubectl logs`
  (`container.pods.getLogs`) or applying Kueue/cluster fixes requires Kubernetes
  Engine Developer (`roles/container.developer`) or Kubernetes Engine Admin
  (`roles/container.admin`). Exporting Cloud Logging and Admin Activity audit
  logs requires Logs Viewer (`roles/logging.viewer`).
- **Scope and related skills**: Upstream Kueue ships experimental interactive
  skills (`kueue-lineage` and `kueue-who-preempted`, documented in
  [Troubleshooting Agent Skills](https://kueue.sigs.k8s.io/docs/tasks/troubleshooting/troubleshooting_agent_skills/))
  for quick object-tree and preemption queries on a live cluster. This skill
  adds offline support-bundle and Cloud Logging compaction, GKE infrastructure
  boundary classification (`Outside Kueue`), and report validation.

## 1. Three-step protocol

The scripts **detect the Kueue release and API version**
(`active_api_schema_reference._detected_kueue_version`, e.g.
`v0.10.x`/`v1beta1` vs `v0.19.x`/`v1beta2`) from controller deployments, CRDs,
object `apiVersion`s or startup/audit logs, and load the **CRD and
`KueueConfiguration` schema for that version**. If `detection_sources` is only
`default:v1beta2`, the version was **assumed** — pass `--kueue-version <tag>`
or confirm the served CRD version before writing remediation YAML.

**Where the schema comes from** (`schema_source` / `config_schema_source`): in
`live` the cluster's served CRDs are used (`live_cluster_crds`); in
`offline_data` bundled CRD manifests are used if present (`bundled_crds`);
otherwise, or if the `live` CRDs cannot be read, release CRDs are read from
`GKE_KUEUE_TROUBLESHOOTING_KUEUE_REPO` or fetched once from GitHub
(`github_release:<tag>`) and cached under
`$XDG_CACHE_HOME/gke-kueue-troubleshooting` (override with
`GKE_KUEUE_TROUBLESHOOTING_CACHE_DIR`). `KueueConfiguration` is not a CRD; in
every mode (`live` included) its field tree is fetched from the
[KueueConfiguration v1beta2 reference](https://kueue.sigs.k8s.io/docs/reference/kueue-config.v1beta2/)
or
[KueueConfiguration v1beta1 reference](https://kueue.sigs.k8s.io/docs/reference/kueue-config.v1beta1/)
matching `config_api_version` (else `builtin_defaults`). `--no-remote-schema`
or `GKE_KUEUE_TROUBLESHOOTING_NO_REMOTE_SCHEMA=1` disables both downloads.

**If `schema_source` is `unavailable`** (`_schema_notice` present): CRD schemas
are never approximated; only `KueueConfiguration` may fall back to
`builtin_defaults`. Note in one sentence at the top of the report that the
release-exact schema was unavailable, name the remedy from `_schema_notice`
(cluster access, bundled CRDs, GitHub access, or `--kueue-version`), and
**continue the diagnosis** using the fields, conditions, and logs in the
snapshot (see [LocalQueue](https://kueue.sigs.k8s.io/docs/concepts/local_queue/)
and
[Topology Aware Scheduling](https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/)).
Remediation YAML still uses the detected `apiVersion`.

**Choose the data mode** (`--mode` or `GKE_KUEUE_TROUBLESHOOTING_MODE`, default
`live`):

- `live`: when `kubectl` reaches the cluster.
- `offline_data`: directory of YAML/JSON manifests (optionally with `logs/`);
  pass `--data-path <dir>`.
- `logs_archive`: exported logs only (no cluster or manifests); export to a
  local file first and pass `--data-path <file-or-dir>` (scoped per
  [Log sources](references/log-sources.md); never `cat` or page raw log exports
  into context).

Pass the **same** `--ledger-path <ledger>` inside a per-run temporary directory
to every script call so concurrent runs never collide; Step 3 verifies quotes
and schema against it. Shell state may not persist between commands: run
`mktemp -d /tmp/kueue-triage.XXXXXX` once and pass the printed literal absolute
path (not a shell variable) in every later command. **Do not read or parse the
ledger.**

> 其余上游内容见 references/overflow.md。
