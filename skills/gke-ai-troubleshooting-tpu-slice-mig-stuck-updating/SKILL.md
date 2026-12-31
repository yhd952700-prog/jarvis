---
name: gke-ai-troubleshooting-tpu-slice-mig-stuck-updating
description: "This skill helps diagnose GKE TPU Dynamic Slice creation failures and JobSet scheduling delays when the Compute Engine managed instance groups (MIGs) that back the TPU node pool aren't stable (`status"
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
  upstream_path: skills/cloud/gke-ai-troubleshooting-tpu-slice-mig-stuck-updating/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Troubleshoot GKE TPU slice creation blocked by an unstable MIG

This skill helps diagnose GKE TPU Dynamic Slice creation failures and JobSet
scheduling delays when the Compute Engine managed instance groups (MIGs) that
back the TPU node pool aren't stable (`status.isStable: false`).

A `SliceCreationFailed` status reason means that slice creation failed because
prerequisites weren't met (for example, required Compute Engine resources are
missing) or preflight checks failed (see
[Use dynamic slicing with a custom scheduler](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)).
A MIG that is still creating, updating, or repairing instances is one cause to
check. This skill checks the slice status first, then the stability of the
backing MIGs.

## Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read [Usage Attribution](references/attribution.md). For commands executed
directly in the terminal (never in generated scripts, Terraform, or user code),
prefix `gcloud` with
`CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:gke-ai-troubleshooting-tpu-slice-mig-stuck-updating)"`
and append `agent-skills/1.0 (skill:gke-ai-troubleshooting-tpu-slice-mig-stuck-updating)` to `User-Agent` headers.

## Prerequisites

- **Google Cloud SDK & Tools**:
  - For installing and initializing `gcloud` (project selection and
    authentication) and enabling the GKE API, follow
    [Before you begin](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md).
  - For installing `kubectl` and configuring cluster credentials, follow the
    "Install kubectl", "Install required plugins", and "Store cluster
    information for kubectl" sections of
    [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md).
- **API Enablement & Billing**:
  - Verify that the project has an active Cloud Billing account.
  - Enable APIs: `container.googleapis.com`, `compute.googleapis.com`, and
    `logging.googleapis.com`.
- **Required IAM Roles**:
  - Logs Viewer (`roles/logging.viewer`): Inspect Cloud Audit Logs for MIG
    errors.
  - Compute Viewer (`roles/compute.viewer`): Check MIG stability (`isStable`)
    and instance progress.
  - Kubernetes Engine Viewer (`roles/container.viewer`): Inspect Slice custom
    resources (`slices.accelerator.gke.io`), nodes, and cluster operations.
- **Documentation**:
  - [Use dynamic slicing with a custom scheduler](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
    (Sections: "Before you begin", "Create a Slice custom resource", "Monitor
    the status of the Slice custom resource", "Verify the status of the nodes
    and the partitions", "Upgrade your node pools")
  - [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md)
    (Sections: "Install kubectl", "Install required plugins", "Store cluster
    information for kubectl")
  - [Add and manage node pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-pools.md)
    (Sections: "View node pools in a Standard cluster")
  - [View information about MIGs and managed instances](https://docs.cloud.google.com/compute/docs/instance-groups/getting-info-about-migs.md)
    (Sections: "Check whether a MIG is stable", "Check the status of managed
    instances", "List instance errors")
  - [Automatically apply VM configuration updates in a MIG](https://docs.cloud.google.com/compute/docs/instance-groups/rolling-out-updates-to-managed-instance-groups.md)
    (Sections: "Verify whether an update rollout is complete")
  - [Manually upgrade a cluster's control plane or node pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/upgrading-a-cluster.md)
    (Sections: "Check node pool upgrade status", "Cancel a node pool upgrade",
    "Resume a node pool upgrade", "Roll back a node pool upgrade")
  - [Auto-repair nodes](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md)
    (Sections: "Get information about recent automated repair events")
  - [Troubleshoot GKE Standard node pools](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/node-pools.md)
    (Sections: "Issue: Node pool creation fails due to insufficient resources")
  - [Troubleshoot TPUs in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/tpus.md)
    (Sections: "Insufficient quota to satisfy the TPU request", "Insufficient
    TPU resources to satisfy the TPU request")
  - [REST Resource: projects.locations.clusters.nodePools](https://docs.cloud.google.com/kubernetes-engine/docs/reference/rest/v1/projects.locations.clusters.nodePools.md)
    (Sections: "Resource: NodePool")
  - [Schedule dynamic slices with Kueue and TAS](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md)
    (Sections: "Monitor the status of the slice")
  - [About TPUs in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/tpus.md)
  - [Get support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md)
    (Sections: "Before you contact support")

> **Read-only rule**: Run read-only diagnostic commands only. Never drain,
> delete, or re-create nodes, or run any other command that changes the cluster.
> Give the user any fix to apply themselves.

When you recommend a fix, link the doc section that describes it.

---

## Diagnostic workflow

### Step 0: Collect context and set the investigation window `[Low Risk]`

Collect the necessary contextual parameters from the user prompt or environment:
- `{project_id}`, `{cluster_name}`, `{location}`, `{nodepool_name}`, and
  `{issue_time}`.
- `{mig_name}` and `{zone}`: Name and zone of the managed instance group that
  backs `{nodepool_name}`, from the node pool's `instanceGroupUrls` field (see
  [View node pools in a Standard cluster](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-pools.md)
  and
  [Resource: NodePool](https://docs.cloud.google.com/kubernetes-engine/docs/reference/rest/v1/projects.locations.clusters.nodePools.md)).
  If `{nodepool_name}` or `{mig_name}` isn't already known from a failing
  `Slice`, find the affected partition, nodes, and backing MIG by following
  [Verify the status of the nodes and the partitions](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md).
- **Time window**: By default, query a 60-minute window `[{issue_time} - 30m,
  {issue_time} + 30m]` (`{start_time}` to `{end_time}`).

---

### Step 1: Detect slice creation failures and MIG errors `[Low Risk]`

> 其余上游内容见 references/overflow.md。
