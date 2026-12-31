---
name: gke-statefulset-without-probes
description: "Use this skill to find, verify, and propose fixes for `StatefulSet` workloads in GKE clusters that are configured with a `PodDisruptionBudget` (PDB) but without container readiness probes (`readinessP"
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
  upstream_path: skills/cloud/gke-statefulset-without-probes/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# GKE StatefulSet without readiness probes

Use this skill to find, verify, and propose fixes for `StatefulSet` workloads in
GKE clusters that are configured with a `PodDisruptionBudget` (PDB) but without
container readiness probes (`readinessProbe`), corresponding to the
`PDB_STATEFULSET_WITHOUT_PROBES` insight subtype.

As explained in the section
[When GKE identifies workloads with vulnerability to disruption](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-disruption-readiness.md),
PDBs respect readiness probes when they look at which Pods can be counted as
healthy. Therefore, if a Pod covered by a PDB does not have a readiness probe
configured, the PDB has limited visibility into whether the Pod is healthy or is
just up and running. A Pod is considered healthy by a PDB when its `Ready`
condition is `True` (see the section
[Healthiness of a Pod](https://kubernetes.io/docs/tasks/run-application/configure-pdb/)),
and a container without a readiness probe defaults to a `Success` readiness
state once started (see the section
[Probe results](https://kubernetes.io/docs/concepts/workloads/pods/probes/)).

> **Read-only rule**: Run read-only diagnostic commands only. Never drain,
> delete, or re-create nodes, never dismiss a recommendation, and never run any
> other command that changes the cluster. Give the user any fix to apply
> themselves.

When guiding the user or recommending a check or fix, always include the exact
linked section names and URLs from this skill in your response (do not search
local repository files to copy commands).

## Usage attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

-   **Google Cloud SDK and tools**:
    -   To install and initialize `gcloud` (project selection and
        authentication) and enable the Kubernetes Engine API
        (`container.googleapis.com`), follow the instructions in the section
        [Before you begin](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/optimize-with-recommenders.md).
        Also ensure that the Recommender API (`recommender.googleapis.com`) is
        enabled to view insights and recommendations.
    -   To install `kubectl` and configure cluster credentials, follow the
        "Install kubectl", "Install required plugins", and "Store cluster
        information for kubectl" sections of
        [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md).
-   **Billing**: Verify that the Google Cloud project has an active Cloud
    Billing account attached.
-   **IAM roles**:
    -   `roles/container.viewer` to read cluster details, StatefulSets, PDBs,
        and GKE diagnosis insights and recommendations.
    -   `roles/container.developer` only if the user later applies the fix.
-   **Documentation**:
    -   [Ensure workloads are disruption-ready](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-disruption-readiness.md)
        (Sections: "Identify workloads with vulnerability to disruption", "When
        GKE identifies workloads with vulnerability to disruption", "Implement
        the guidance to improve disruption readiness")
    -   [Optimize your usage of GKE with insights and recommendations](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/optimize-with-recommenders.md)
        (Sections: "Before you begin", "View insights and recommendations")
    -   [Deploying a stateful application](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/stateful-apps.md)
        (Sections: "Inspecting a StatefulSet", "Updating a StatefulSet",
        "Inspecting update rollout", "Update strategies")
    -   [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md)
        (Sections: "Install kubectl", "Install required plugins", "Store cluster
        information for kubectl")
    -   [Manage clusters](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/managing-clusters.md)
        (Sections: "View your clusters")
    -   [Deploy a Redis cluster on GKE](https://docs.cloud.google.com/kubernetes-engine/docs/tutorials/upgrading-stateful-workload.md)
        (Sections: "Create a Redis Cluster on GKE")
    -   [Node upgrade strategies](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/node-pool-upgrade-strategies.md)
        (Sections: "maxSurge: GKE creates a new surge node before removing an
        existing one", "maxUnavailable: GKE makes an existing node unavailable
        to recreate it", "Phase 3: Drain blue pool")
    -   [Autopilot cluster upgrades](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cluster-upgrades-autopilot.md)
        (Sections: "Automatic node upgrades")
    -   [Troubleshoot cluster upgrades](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/upgrades.md)
        (Sections: "Troubleshoot node pool upgrades taking longer than usual")
    -   [Environment architecture](https://docs.cloud.google.com/composer/docs/composer-2/environment-architecture.md)
        (Sections: "Environment's cluster")
    -   [Get support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md)
        (Sections: "Before you contact support", "Recommendations for efficient
        support")
    -   [Configure Liveness, Readiness and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
        (Sections: "Define readiness probes", "Define a liveness command")
    -   [Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)
        (Sections: "Liveness probe", "Startup probe", "Check mechanisms", "Probe
        results")
    -   [Specifying a Disruption Budget for your Application](https://kubernetes.io/docs/tasks/run-application/configure-pdb/)
        (Sections: "Specifying a PodDisruptionBudget", "Healthiness of a Pod",
        "Check the status of the PDB", "Unhealthy Pod Eviction Policy")

This skill only reads cluster and recommender state and creates no billable
resources, so no teardown is required.

--------------------------------------------------------------------------------

## Diagnostic workflow

> 其余上游内容见 references/overflow.md。
