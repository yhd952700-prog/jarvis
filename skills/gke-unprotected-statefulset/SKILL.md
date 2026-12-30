---
name: gke-unprotected-statefulset
description: "Use this skill to find, verify, and propose fixes for GKE `StatefulSet` workloads lacking a matching `PodDisruptionBudget` (PDB), subtype `PDB_UNPROTECTED_STATEFULSET`. Without a matching PDB, volunta"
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
  upstream_path: skills/cloud/gke-unprotected-statefulset/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# GKE unprotected StatefulSet skill

Use this skill to find, verify, and propose fixes for GKE `StatefulSet`
workloads lacking a matching `PodDisruptionBudget` (PDB), subtype
`PDB_UNPROTECTED_STATEFULSET`. Without a matching PDB, voluntary node drains can
take down all Pods at once or drop a stateful app below quorum; a zero-budget
PDB triggers `PDB_UNPERMISSIVE`, which GKE violates after one hour (see
[When GKE identifies workloads with vulnerability to disruption](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-disruption-readiness.md)
and "Dealing with disruptions" and "Pod disruption budgets" in
[Disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)).

> **Read-only rule**: Run read-only diagnostic commands only. Never drain,
> delete, or re-create nodes, create or modify Kubernetes resources, dismiss or
> change insight or recommendation state, or run any other command that changes
> the cluster or project. Give the user any fix to apply themselves.

## Usage attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, read and
follow [Usage Attribution](references/attribution.md).

## Prerequisites

1.  **Google Cloud CLI, APIs, and billing**: If `gcloud` is missing or
    uninitialized or `container.googleapis.com` is disabled, point the user to
    [Before you begin](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/optimize-with-recommenders.md)
    (never enable APIs or install software yourself). If
    `recommender.googleapis.com` is disabled, point the user to "gcloud" in
    [Enable the API](https://docs.cloud.google.com/recommender/docs/enable-api.md).
    The project needs an active Cloud Billing account.
2.  **`kubectl` and cluster credentials**: If `kubectl` or required auth plugins
    are missing, point the user to "Install kubectl" and "Install required
    plugins" in
    [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md),
    and use "Store cluster information for kubectl" on that page to configure
    cluster credentials for `kubectl`.
3.  **IAM roles**: Under
    [Google Kubernetes Engine roles](https://docs.cloud.google.com/iam/docs/roles-permissions/container.md)
    and
    [Required roles](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/optimize-with-recommenders.md):
    *   Kubernetes Engine Viewer (`roles/container.viewer`) to configure
        credentials and read clusters, StatefulSets, PDBs, insights, and
        recommendations.
    *   Kubernetes Engine Developer (`roles/container.developer`) only for the
        user to create/update PDBs, update/scale StatefulSets, or dismiss
        recommendations.
    *   Kubernetes Engine Cluster Admin (`roles/container.clusterAdmin`) only
        for the user to configure cluster maintenance windows/exclusions or
        Standard node-pool maintenance exclusions.
4.  **Documentation**:
    *   [Ensure workloads are disruption-ready](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-disruption-readiness.md)
        (Sections: "Identify workloads with vulnerability to disruption", "When
        GKE identifies workloads with vulnerability to disruption", "Implement
        the guidance to improve disruption readiness")
    *   [Optimize your usage of GKE with insights and recommendations](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/optimize-with-recommenders.md)
        (Sections: "Before you begin", "Required roles", "View insights and
        recommendations", "Dismiss or restore recommendations", "Dismiss
        recommendations using the Google Cloud CLI")
    *   [Enable the API](https://docs.cloud.google.com/recommender/docs/enable-api.md)
        (Sections: "gcloud")
    *   [Insights](https://docs.cloud.google.com/recommender/docs/insights/using-insights.md)
        (Sections: "Description", "Content", "Target Resources", "State Info",
        "Severity", "Last Refresh Time")
    *   [Google Kubernetes Engine roles and permissions](https://docs.cloud.google.com/iam/docs/roles-permissions/container.md)
        (Sections: "Google Kubernetes Engine roles")
    *   [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md)
        (Sections: "Install kubectl", "Install required plugins", "Store cluster
        information for kubectl")
    *   [Manage clusters](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/managing-clusters.md)
        (Sections: "View your clusters")
    *   [Deploying a stateful application](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/stateful-apps.md)
        (Sections: "Creating a StatefulSet", "Inspecting a StatefulSet",
        "Updating a StatefulSet", "Scaling a StatefulSet")
    *   [Node upgrade strategies](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/node-pool-upgrade-strategies.md)
        (Sections: "maxSurge: GKE creates a new surge node before removing an
        existing one", "maxUnavailable: GKE makes an existing node unavailable
        to recreate it", "Phase 3: Drain blue pool", "Phase 5: Delete blue
        pool")
    *   [Autopilot cluster upgrades](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cluster-upgrades-autopilot.md)
        (Sections: "Automatic node upgrades")
    *   [Troubleshoot cluster upgrades](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/upgrades.md)
        (Sections: "Troubleshoot node pool upgrades taking longer than usual")
    *   [Maintenance windows and exclusions](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/maintenance-windows-and-exclusions.md)
        (Sections: "Automatic maintenance that doesn't respect GKE maintenance
        policies", "Maintenance windows", "Maintenance exclusions", "Node pool
        maintenance exclusions", "Limitations on configuring maintenance
        exclusions", "Example: Company's legacy database not resilient to node
        pool upgrades")
    *   [Configure maintenance windows and exclusions](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/maintenance-windows-and-exclusions.md)
        (Sections: "Configure a maintenance window", "Configure a maintenance
        exclusion")
    *   [Environment architecture](https://docs.cloud.google.com/composer/docs/composer-2/environment-architecture.md)
        (Sections: "Environment's cluster")
    *   [Get support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md)
        (Sections: "Before you contact support", "Recommendations for efficient
        support")
    *   [Disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)
        (Sections: "Voluntary and involuntary disruptions", "Dealing with
        disruptions", "Pod disruption budgets")
    *   [Specifying a Disruption Budget for your Application](https://kubernetes.io/docs/tasks/run-application/configure-pdb/)
        (Sections: "Identify an Application to Protect", "Think about how your
        application reacts to disruptions", "Rounding logic when specifying
    

> 其余上游内容见 references/overflow.md。
