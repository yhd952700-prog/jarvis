---
name: compute-mig-autoscaling-troubleshooting
description: "This skill diagnoses and resolves autoscaling failures in Google Compute Engine **Managed Instance Groups (MIGs)**. It isolates root causes across **Project Quotas vs. Physical Zonal Stockouts**, **Au"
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
  upstream_path: skills/cloud/compute-mig-autoscaling-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine Managed Instance Group (MIG) Autoscaling Troubleshooting

This skill diagnoses and resolves autoscaling failures in Google Compute Engine
**Managed Instance Groups (MIGs)**. It isolates root causes across
**Project Quotas vs. Physical Zonal Stockouts**, **Autoscaler Policy Limits
(`maxNumReplicas`, `minNumReplicas: 0` scale-to-zero rules, `scaleInControl`,
`mode`, `--cool-down-period`, Load Balancer `UTILIZATION` vs. `RATE`)**, and
**Cloud Monitoring Metric / Service Agent IAM Availability**.

> **MCP Tools:** `get_instance_group_manager_basic_info`,
> `list_instance_group_managers`, `list_managed_instances`,
> `list_instance_templates`, `get_instance_template_basic_info`,
> `get_instance_template_properties`

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

---

## Prerequisites & Environment Setup

Any host, project, IAM, or MIG modifications (installing `gcloud`, configuring
MCP, enabling APIs or Log Analytics, adding IAM bindings, updating autoscalers
or backend services, or deleting resources) must be explicitly approved by the
user before execution.

1. **Google Cloud SDK**: Verify `gcloud` is installed (`gcloud --version`). If
   missing or outdated, seek user approval before installing via
   [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
2. **Compute Engine MCP Server & Capability Boundary**:
   - The Compute Engine MCP server
     ([Use the Compute Engine MCP server](https://docs.cloud.google.com/compute/docs/use-compute-engine-mcp.md))
     exposes read-only **zonal** MIG and template discovery tools
     (`get_instance_group_manager_basic_info`, `list_instance_group_managers`,
     `list_managed_instances`, `list_instance_templates`,
     `get_instance_template_basic_info`, `get_instance_template_properties`) and
     requires `roles/mcp.toolUser`.
   - **Critical Routing Rule**: `get_instance_group_manager_basic_info` requires
     a single `zone` (no regional MIG RPCs exist in Compute Engine MCP) and
     returns `InstanceGroupManagerBasicInfo` (`name`, `id`, `instance_template`,
     `target_size`, `status`), which **omits `autoscaler.status`,
     `autoscaler.statusDetails`, `autoscaler.recommendedSize`, and
     `autoscaler.autoscalingPolicy`**. Compute Engine MCP also lacks
     `list-errors`, Cloud Logging/Monitoring queries, and `update-autoscaling` /
     `set-autoscaling` mutations. Always route regional MIG inspection,
     `autoscaler.*` diagnostics, `list-errors`, Cloud Logging/Monitoring
     queries, and autoscaling mutations to `gcloud` (or Compute Engine /
     Monitoring / Logging REST APIs).
3. **Authentication**: Local CLI (`gcloud auth login`), Application Default
   Credentials (`gcloud auth application-default login`), or Service Accounts
   (`GOOGLE_APPLICATION_CREDENTIALS`).
4. **Project, Region, Billing & API Enablement**:
   ```sh
   gcloud config set project {project_id}
   gcloud config set compute/region {region}
   gcloud config set compute/zone {zone}
   gcloud services enable compute.googleapis.com logging.googleapis.com monitoring.googleapis.com
   ```
   *Note: An active billing account attachment is required (even when using Free
   Tier eligible resources). Default to a well-supported region such as
   `us-central1` if unspecified, and consult
   [Google Cloud locations](https://cloud.google.com/about/locations) to verify
   regional and zonal machine family availability.*
5. **Required IAM Roles**:
   - **Human Caller / Agent Roles**: `roles/compute.viewer`,
     `roles/logging.viewer` (plus `roles/logging.viewAccessor` for Log
     Analytics, and `roles/bigquery.jobUser` + `roles/bigquery.dataViewer` for
     linked BigQuery datasets), and `roles/monitoring.viewer` for read-only
     diagnostics; `roles/compute.instanceAdmin.v1` (plus
     `roles/iam.serviceAccountUser` when updating templates with a VM service
     account, `roles/compute.loadBalancerAdmin` for Backend Service updates, and
     `roles/resourcemanager.projectIamAdmin` to repair project IAM bindings) for
     remediation; and `roles/mcp.toolUser` for Compute Engine MCP calls.
   - **Google-Managed Service Agents (Project-Level)**:
     - **Compute Engine Service Agent**
       (`service-{project_number}@compute-system.iam.gserviceaccount.com`):
       requires `roles/compute.serviceAgent` (includes Cloud Monitoring metric
       read permissions).
     - **Google APIs Service Agent**
       (`{project_number}@cloudservices.gserviceaccount.com`): requires
       `roles/compute.instanceGroupManagerServiceAgent` (creates and deletes MIG
       member VMs).

---

## Step 1: Identify Problem Scope & Inspect Autoscaler Status

### A. Inspect Live MIG Stability, Autoscaler Status & Per-VM Actuation Errors

Inspect `status.isStable`, `autoscaler.status`, `autoscaler.statusDetails`,
`autoscaler.recommendedSize`, `autoscaler.autoscalingPolicy`, and `targetSize`
via `gcloud compute instance-groups managed describe` (pass `--region={region}`
for Regional MIGs or `--zone={zone}` for Zonal MIGs), and run `gcloud compute
instance-groups managed list-errors` to surface asynchronous VM creation errors:

```sh
# 1. Inspect Autoscaler status, statusDetails, recommendedSize, and policy (Regional MIG):
gcloud compute instance-groups managed describe {mig_name} --project={project_id} --region={region} \
    --format="yaml(name, targetSize, status.isStable, autoscaler.status, autoscaler.statusDetails, autoscaler.recommendedSize, autoscaler.autoscalingPolicy)"

# (For a Zonal MIG, replace --region={region} with --zone={zone}:)
gcloud compute instance-groups managed describe {mig_name} --project={project_id} --zone={zone} \
    --format="yaml(name, targetSize, status.isStable, autoscaler.status, autoscaler.statusDetails, autoscaler.recommendedSize, autoscaler.autoscalingPolicy)"

# 2. Inspect per-instance actuation errors logged by the MIG controller:
gcloud compute instance-groups managed list-errors {mig_name} --project={project_id} --region={region} --limit=25
```

> 其余上游内容见 references/overflow.md。
