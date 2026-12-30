---
name: compute-host-events-troubleshooting
description: "This skill diagnoses unexpected Google Compute Engine VM restarts, terminations, and unresponsiveness caused by infrastructure host events (`compute.instances.hostError`, `compute.instances.migrateOnH"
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
  upstream_path: skills/cloud/compute-host-events-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine VM Host Events & Infrastructure Crash Troubleshooting

This skill diagnoses unexpected Google Compute Engine VM restarts,
terminations, and unresponsiveness caused by infrastructure host events
(`compute.instances.hostError`, `compute.instances.migrateOnHostMaintenance`,
`compute.instances.terminateOnHostMaintenance`, `compute.instances.preempted`,
`compute.instances.automaticRestart`) or guest-OS-initiated shutdowns
(`compute.instances.guestTerminate`). It provides authoritative Cloud Audit Log
queries, Log Analytics `_Required._AllLogs` SQL aggregations, upcoming
maintenance window checks, and host scheduling remediations.

> **MCP Tools:** `get_instance_basic_info`, `list_instances`,
> `list_instance_attached_disks`, `start_instance`, `stop_instance`,
> `reset_instance`, `delete_instance`, `get_zone_operation`

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

---

## Prerequisites & Environment Setup

Any host or project modifications (installing or updating `gcloud`, configuring
the Compute Engine MCP server, enabling APIs or Log Analytics, mutating VM
scheduling/metadata, creating log-based metrics, or deleting resources) must be
explicitly approved by the user before execution.

1. **Google Cloud SDK**: Verify `gcloud` is installed (`gcloud --version`). If
   missing or outdated, ask the user for approval before installing via
   [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
2. **Compute Engine MCP Server & Capability Boundary**:
   - The Compute Engine MCP server
     ([Use the Compute Engine MCP server](https://docs.cloud.google.com/compute/docs/use-compute-engine-mcp.md))
     exposes zonal VM discovery and lifecycle tools (`get_instance_basic_info`,
     `list_instances`, `list_instance_attached_disks`, `start_instance`,
     `stop_instance`, `reset_instance`, `delete_instance`,
     `get_zone_operation`, requiring `roles/mcp.toolUser`).
   - **Critical Routing Rule**: `get_instance_basic_info` returns a reduced
     `InstanceBasicInfo` projection (`name`, `id`, `status`, `machine_type`,
     `create_time`, `guest_accelerators`) that **omits `scheduling` and
     `resourceStatus.upcomingMaintenance`**, and Compute Engine MCP does **not**
     expose tools for Cloud Logging queries, serial console output,
     `set-scheduling`, `perform-maintenance`, or instance metadata updates.
     Always route full scheduling inspection, upcoming maintenance checks,
     serial port output, audit log queries, and scheduling/metadata mutations to
     `gcloud` (or Compute Engine / Cloud Logging REST APIs).
3. **Authentication**:
   - Local CLI: `gcloud auth login`
   - Application Default Credentials: `gcloud auth application-default login`
   - Service Accounts: Set `GOOGLE_APPLICATION_CREDENTIALS` to your service
     account credentials path.
4. **Project, Region & Billing**:
   ```sh
   gcloud config set project {project_id}
   gcloud config set compute/region {region}
   gcloud config set compute/zone {zone}
   ```
   *Note: An active billing account attachment is required (even when evaluating
   Free Tier eligible resources). If no region is specified, default to
   `us-central1` (`us-central1-a`), and check
   [Google Cloud locations](https://cloud.google.com/about/locations) for
   regional hardware availability.*
5. **API Enablement**:
   ```sh
   gcloud services enable compute.googleapis.com logging.googleapis.com monitoring.googleapis.com
   ```
6. **Required IAM Roles**:
   - **Read-Only Diagnostics**: `roles/compute.viewer` (instance scheduling and
     serial console output), `roles/logging.viewer` (or
     `roles/logging.privateLogViewer` to read `system_event` and `activity`
     audit logs), and `roles/logging.viewAccessor` for Log Analytics queries in
     Cloud Logging (plus `roles/bigquery.jobUser` and
     `roles/bigquery.dataViewer` when querying a linked Log Analytics dataset
     from BigQuery Studio or `bq`).
   - **Remediation & MCP**: `roles/compute.instanceAdmin.v1` (to run
     `set-scheduling`, `perform-maintenance`, `add-metadata`, or
     `remove-metadata`), `roles/logging.configWriter` (to create log-based
     metrics), and `roles/mcp.toolUser` (for Compute Engine MCP calls).

---

## Diagnostic Workflow: Classify the Termination Event

When a user reports an unexpected VM reboot, stop, or crash, run targeted Cloud
Logging queries against `cloudaudit.googleapis.com/system_event` (Compute Engine
infrastructure events) and `cloudaudit.googleapis.com/activity`
(caller-initiated API stops/resets). Always pass `--freshness=7d` (or a window
covering the incident timestamp) because `gcloud logging read` defaults
`--freshness` to `1d` and silently returns zero rows for incidents older than 24
hours. See
[Troubleshooting VM shutdowns and reboots](https://docs.cloud.google.com/compute/docs/troubleshooting/troubleshooting-reboots.md).

### Key Distinction: `hostError` vs. Planned Maintenance vs. `preempted`

- **`compute.instances.hostError` (Unplanned Hardware/Hypervisor Crash)**:
  Indicates an unexpected hardware or hypervisor failure on the physical server
  hosting the VM. If `scheduling.automaticRestart` is `true`
  (`--restart-on-failure`), Compute Engine automatically restarts the VM on a
  healthy physical host (typically within **3 to 5.5 minutes** from detection on
  standard VMs, logging `compute.instances.automaticRestart`). On VMs with
  attached Local SSDs, Compute Engine logs `compute.instances.hostError` with
  `operation.first="true"` when Local SSD recovery begins and
  `operation.last="true"` when recovery completes or reaches
  `scheduling.localSsdRecoveryTimeout`.
- **`compute.instances.migrateOnHostMaintenance` /
  `compute.instances.terminateOnHostMaintenance` (Planned Infrastructure
  Maintenance)**: Compute Engine logs these exact `system_event` method names
  (along with `compute.instances.upcomingMaintenance` notifications) during
  scheduled hardware or hypervisor updates. Depending on `onHostMaintenance`,
  the VM either transparently live-migrates (`MIGRATE` ->
  `compute.instances.migrateOnHostMaintenance`) or terminates (`TERMINATE` ->
  `compute.instances.terminateOnHostMaintenance`, followed by
  `compute.instances.automaticRestart` if `automaticRestart: true`).
- **`compute.instances.preempted` (Spot / Preemptible VM Reclaimed)**: Indicates
  Compute Engine reclaimed capacity from a Spot VM or Preemptible VM.

### 1. Query Infrastructure Host Events & Caller Stops in Cloud Logging

Run this `gcloud logging read` command to determine whether `{vm_name}`
experienced a physical host error, planned maintenance, Spot preemption, MIG
recreation, or an external caller-initiated API stop/reset:

> 其余上游内容见 references/overflow.md。
