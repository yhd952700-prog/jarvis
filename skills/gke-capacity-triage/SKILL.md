---
name: gke-capacity-triage
description: "When Compute Engine can't create a ComputeClass priority's machine shape or the project hits a quota limit, the cluster autoscaler falls back to the next rule in `priorities` per [Analyze autoscaler f"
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
  upstream_path: skills/cloud/gke-capacity-triage/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Triage GKE capacity constraints for a Pending workload

When Compute Engine can't create a ComputeClass priority's machine shape or
the project hits a quota limit, the cluster autoscaler falls back to the next
rule in `priorities` per
[Analyze autoscaler fallback behavior](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/custom-computeclass.md).
Pods stay `Pending` when no rule can be satisfied, the Pod or its volume pins
a zone that is out of the shape, or the cause is not capacity. This skill
orders the checks, separates quota from resource availability and from
configuration causes, and drafts the change for the user to apply.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

- **Google Cloud CLI and tools**:
  - For installing and initializing `gcloud` and enabling the GKE API, follow
    [Before you begin](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-attributes-compute-classes.md).
  - For installing `kubectl` and getting cluster credentials, follow the
    "Install kubectl", "Install required plugins", and "Store cluster
    information for kubectl" sections of
    [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md).
- **Billing**: The project needs an active Cloud Billing account.
- **Required IAM roles** (read-only triage): `roles/container.viewer` and
  `roles/logging.viewer` ("Before you begin" of
  [Troubleshoot custom ComputeClass issues](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/custom-computeclass.md));
  Monitoring Viewer (`roles/monitoring.viewer`) for GKE 1.37+ Cloud Monitoring
  checks ("Before you begin" of
  [Create charts with Metrics Explorer](https://docs.cloud.google.com/monitoring/charts/metrics-explorer.md));
  Compute Viewer (`roles/compute.viewer`) for Spot availability and
  preemption-rate checks ("Required roles" of
  [View the availability of Spot VMs](https://docs.cloud.google.com/compute/docs/instances/view-vm-availability.md)
  and
  [View the preemption rate and pricing for Spot VMs](https://docs.cloud.google.com/compute/docs/instances/view-spot-preemption-price.md));
  `compute.reservations.list` and `compute.reservations.get` ("Required
  permissions" of
  [View reservations or future reservation requests](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md));
  and
  [Permissions for viewing quota](https://docs.cloud.google.com/docs/quotas/permissions.md)
  for the quota check. The user who applies a ComputeClass change needs
  Kubernetes Engine Admin (`roles/container.admin`) or equivalent RBAC.
- **Documentation**:
  - [Control autoscaled node attributes with custom ComputeClasses](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-attributes-compute-classes.md)
  - [Install kubectl and configure cluster access](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl.md)
  - [Create charts with Metrics Explorer](https://docs.cloud.google.com/monitoring/charts/metrics-explorer.md)
  - [Quota permissions](https://docs.cloud.google.com/docs/quotas/permissions.md)
  - [Troubleshoot custom ComputeClass issues](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/custom-computeclass.md)
  - [Troubleshoot capacity buffers](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/capacity-buffers.md)
  - [Troubleshoot cluster autoscaler not scaling up](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/cluster-autoscaler-scale-up.md)
  - [View cluster autoscaler events and metrics](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-autoscaler-visibility.md)
  - [About GKE cluster autoscaling](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cluster-autoscaler.md)
  - [Autoscaling a cluster](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-autoscaler.md)
  - [About custom ComputeClasses](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/about-custom-compute-classes.md)
  - [Best practices for ComputeClasses](https://docs.cloud.google.com/kubernetes-engine/docs/best-practices/computeclasses.md)
  - [ComputeClass](https://docs.cloud.google.com/kubernetes-engine/docs/reference/crds/computeclass.md)
  - [About GKE node sizing](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/plan-node-sizes.md)
  - [Place GKE Pods in specific zones](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/gke-zonal-topology.md)
  - [Troubleshooting Autopilot clusters](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/autopilot-clusters.md)
  - [Troubleshoot IP address management in VPC clusters](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/vpc-clusters.md)
  - [Allocation quotas](https://docs.cloud.google.com/compute/resource-usage.md)
  - [View and manage quotas](https://docs.cloud.google.com/docs/quotas/view-manage.md)
  - [Troubleshoot resource availability errors](https://docs.cloud.google.com/compute/docs/troubleshooting/troubleshooting-resource-availability.md)
  - [View the availability of Spot VMs](https://docs.cloud.google.com/compute/docs/instances/view-vm-availability.md)
  - [View the preemption rate and pricing for Spot VMs](https://docs.cloud.google.com/compute/docs/instances/view-spot-preemption-price.md)
  - [View reservations or future reservation requests](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md)
  - [Troubleshoot nodes with the NotReady status in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/node-notready.md)
  - [Spot VMs](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/spot-vms.md)
  - [About GPU, TPU, and H4D consumption with flex-start provisioning mode](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/dws.md)
  - [About Flex-start VMs](https://docs.cloud.google.com/compute/docs/instances/about-flex-start-vms.md)
  - [Run a large-scale workload with flex-start with queued provisioning](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/provisioningrequest.md)
  - [Consuming reserved zonal resources](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/consuming-reservations.md)
  - [About TPUs in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/tpus.md)
  - [Troubleshoot TPUs in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/tpus.md)
  - [Persistent Disk](https://docs.cloud.google.com/compute/docs/disks/persistent-disks.md)
  - [Google Cloud Hyperdisk overview](https://docs.cloud.google.com/compute/docs/disks/hyperdisks.md)
  - [Get support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md)

> 其余上游内容见 references/overflow.md。
