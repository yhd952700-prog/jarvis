---
name: compute-resource-availability-troubleshooting
description: "> **MCP Tools:** `list_machine_types`, `list_accelerator_types`, > `get_zone_operation`, `list_instance_group_managers`, > `list_managed_instances`, `list_reservations`, `get_reservation_details`"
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
  upstream_path: skills/cloud/compute-resource-availability-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine Resource Availability and Stockout Troubleshooting

> **MCP Tools:** `list_machine_types`, `list_accelerator_types`,
> `get_zone_operation`, `list_instance_group_managers`,
> `list_managed_instances`, `list_reservations`, `get_reservation_details`

This skill diagnoses and resolves Google Compute Engine resource availability
errors (capacity stockouts). It provides immediate tactical workarounds to get
blocked workloads running and long-term architectural mitigations using
Regional Managed Instance Group (MIG) distribution shapes, Instance
Flexibility, Dynamic Workload Scheduler (DWS) Flex-Start, and On-Demand
Capacity Reservations.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

---

## Prerequisites & Environment Setup

Any host, project, IAM, or Compute Engine resource modifications (installing
`gcloud`, configuring MCP, enabling APIs or Log Analytics, creating instances
or reservations, updating MIGs, or deleting resources) must be explicitly
approved by the user before execution.

1. **Google Cloud CLI**: Verify `gcloud` is installed (`gcloud --version`). If
   missing or outdated, ask the user for approval before installing via
   [Install the Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
2. **Compute Engine MCP Server & Capability Boundary**: When the Compute Engine
   MCP server is configured (see
   [Use the Compute Engine MCP server](https://docs.cloud.google.com/compute/docs/use-compute-engine-mcp.md);
   requires `roles/mcp.toolUser`), prefer its read-only discovery tools before
   falling back to `gcloud`:
   - `list_machine_types` and `list_accelerator_types` to check whether a
     machine shape or GPU accelerator is offered in a target zone.
   - `get_zone_operation` to inspect a failed zonal operation's `error.errors`
     array (`ZONE_RESOURCE_POOL_EXHAUSTED`,
     `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS`, or `QUOTA_EXCEEDED`).
   - `list_instance_group_managers` and `list_managed_instances` to inspect
     **zonal** MIGs and per-instance `currentAction` / `lastAttempt.errors`
     (note: all Compute Engine MCP MIG tools—`list_instance_group_managers`,
     `list_managed_instances`, and `get_instance_group_manager_basic_info`—only
     accept a `zone` parameter and cannot inspect **regional** MIGs; use
     `gcloud` with `--region={region}` or REST for regional MIGs).
   - `list_reservations` and `get_reservation_details` to inspect existing
     zonal reservation capacity (`specificReservation.count` vs.
     `specificReservation.inUseCount`).
   - **MCP Limitations (Use `gcloud` or REST Instead)**: MCP `create_instance`
     does **not** expose `provisioning_model` (`FLEX_START` / `SPOT`),
     `max_run_duration`, `instance_termination_action`, or
     `reservation_affinity`. MCP also lacks tools for Cloud Logging queries
     (`gcloud logging read`), Spot Capacity Advisor
     (`gcloud beta compute advice capacity`), Bulk Insert
     (`gcloud compute instances bulk create`), MIG distribution updates
     (`gcloud compute instance-groups managed update`), and reservation
     creation or deletion (`gcloud compute reservations create` / `delete`).
     Always use `gcloud` or the Compute Engine REST API for those operations.
3. **Authentication**: Local CLI (`gcloud auth login`), Application Default
   Credentials (`gcloud auth application-default login`), or headless/CI-CD via
   `GOOGLE_APPLICATION_CREDENTIALS` or Workload Identity Federation.
4. **Project, Region, Billing & API Enablement**:
   ```sh
   gcloud config set project {project_id}
   gcloud config set compute/region {region}
   gcloud config set compute/zone {zone}
   gcloud services enable compute.googleapis.com logging.googleapis.com
   ```
   *Note: An active billing account attachment is required (even for Free Tier
   eligible resources such as `e2-micro`). Never hardcode regions or zones;
   confirm `{project_id}`, `{region}`, and `{zone}` (defaulting to a
   well-supported region such as `us-central1` / `us-central1-a` if
   unspecified), and consult
   [Google Cloud Locations](https://cloud.google.com/about/locations) to verify
   regional and zonal availability (preview features and specialized GPUs/TPUs
   are restricted to specific locations).*
5. **Required IAM Roles**:
   - **Read-Only Diagnostics & Capacity Advice**: `roles/compute.viewer` and
     `roles/logging.viewer`.
   - **Log Analytics SQL (`_Default._AllLogs`)**: `roles/logging.viewAccessor`
     (plus `roles/bigquery.jobUser` and `roles/bigquery.dataViewer` when
     querying via a linked BigQuery dataset).
   - **Instance & MIG Remediation**: `roles/compute.instanceAdmin.v1` (plus
     `roles/iam.serviceAccountUser` when attaching a service account to VMs).
   - **Reservation Creation & Teardown**: `roles/compute.admin` (or a custom
     role granting `compute.reservations.create`, `compute.reservations.update`,
     and `compute.reservations.delete`, which are **not** included in
     `roles/compute.instanceAdmin.v1`).
   - **MCP Tool Invocation**: `roles/mcp.toolUser`.

---

## Step 1: Verify Stockout Scope & Distinguish from Quota Errors

### A. Core Domain Rules (Explain to User)

Before taking action, clarify these three foundational Compute Engine behaviors
(see
[Troubleshooting resource availability errors](https://docs.cloud.google.com/compute/docs/troubleshooting/troubleshooting-resource-availability.md)):

1. **Stockout != Quota**: `ZONE_RESOURCE_POOL_EXHAUSTED` (and
   `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS`) means physical hardware
   capacity for that specific resource pool in that specific zone is
   temporarily full. Increasing project quota (**IAM & Admin > Quotas & System
   Limits**) will **not** resolve a physical stockout. Conversely,
   `QUOTA_EXCEEDED` means the project's administrative quota ceiling has been
   reached regardless of physical hardware availability. When returned,
   `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS` also includes `errorInfo.reason`
   (such as `configuration_availability` for unsupported hardware combinations
   that will not succeed on retry) and `errorInfo.metadata.zonesAvailable`
   listing sibling zones with capacity.
2. **Scoped to Specific Shape & Zone**: A stockout applies only to the exact
   machine shape or accelerator (for example, `g2-standard-4` or
   `c4-standard-32`) in that zone (for example, `us-central1-a`). Sibling zones
   (`us-central1-b`, `us-central1-c`, `us-central1-f`) or smaller shapes
   (`c4-standard-16`) frequently have ample capacity.
3. **Existing Running VMs Are Safe**: Resource availability errors affect only
   **new capacity allocations** (creating new VMs, starting stopped
   `TERMINATED` VMs, changing machine types, or MIG scale-out). Currently
   running `RUNNING` VMs in the zone are unaffected.

### B. Query Cloud Audit Logs for Resource Availability vs. Quota Failures

> 其余上游内容见 references/overflow.md。
