---
name: compute-on-demand-reservations
description: "The `compute-on-demand-reservations` skill inspects and manages active Google Compute Engine (GCE) On-Demand reservations. It determines whether guaranteed capacity is available, calculates consumptio"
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
  upstream_path: skills/cloud/compute-on-demand-reservations/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine On-Demand Reservations

The `compute-on-demand-reservations` skill inspects and manages active Google Compute Engine (GCE) On-Demand reservations. It determines whether guaranteed capacity is available, calculates consumption, verifies instance targeting policies, and audits cross-project sharing.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST read and follow the instructions in [Usage Attribution](references/attribution.md).

---

## Prerequisites, IAM & Billing

Before querying or managing On-Demand reservations, ensure the environment meets these requirements:

1. **Project & Region Configuration**: Prefer passing `--project={project_id}` and `--zone={zone}` directly on each command to avoid overwriting global workstation state, or obtain explicit user confirmation before setting defaults (e.g., `us-central1` / `us-central1-a`):
   ```bash
   gcloud config set project {project_id}
   gcloud config set compute/region {region}
   gcloud config set compute/zone {zone}
   ```
2. **Billing & API Enablement**: Ensure the project has an active billing account attached and the Compute Engine API is enabled:
   ```bash
   gcloud services enable compute.googleapis.com --project={project_id}
   ```
3. **Google Cloud CLI & Authentication**: Ensure the
   [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md) is
   installed (never execute unprompted host installation commands such as
   `apt-get` or piped shell installer scripts without explicit user approval;
   direct the user to the installation guide instead), then authenticate via
   `gcloud auth login` (for interactive CLI), `gcloud auth application-default
   login` (for SDKs), or `GOOGLE_APPLICATION_CREDENTIALS` (for service
   accounts).
4. **IAM Permissions**:
   * **Read-Only Inspection (`list`, `describe`)**: Grant `roles/compute.viewer` (or custom role with `compute.reservations.list` and `compute.reservations.get`).
   * **Reservation Lifecycle (`create`, `update`, `delete`)**: Grant `roles/compute.admin` (or custom role with `compute.reservations.create`, `compute.reservations.resize`, `compute.reservations.update`, and `compute.reservations.delete`).
   * **Consuming Reservations (`instances create`)**: Grant `roles/compute.instanceAdmin.v1` on the project launching VMs (and on **both** the host/owner project and the consumer project when consuming a shared reservation).
5. **Quota & Organization Policy**: Creating an On-Demand reservation immediately consumes regional CPU, GPU, or Local SSD quota. For **shared reservations**, Compute Engine deducts regional quota in **both** the host project (at reservation creation) and the consumer project (when VMs launch), and requires the host project to be allowlisted in organization policy `constraints/compute.sharedReservationsOwnerProjects`.
6. **Billing & Pricing Warning**: On-Demand reservations are billed immediately
   upon creation at the full On-Demand VM rate whether or not VMs are running
   and consuming the reservation. Review
   [Compute Engine Pricing](https://cloud.google.com/compute/pricing),
   [Available Regions and Zones](https://docs.cloud.google.com/compute/docs/regions-zones.md),
   and [Google Cloud Locations](https://cloud.google.com/about/locations)
   (strip `.md` suffixes when presenting documentation URLs to human users)
   before provisioning.

---

## Command Syntax & Reference

### 1. List Reservations in a Project / Zone

```bash
gcloud compute reservations list \
  --project={project_id} \
  [--filter="zone:({zone})"] \
  [--format="table(name,zone.basename(),specificReservation.instanceProperties.machineType.basename(),specificReservation.assuredCount,specificReservation.inUseCount,specificReservation.count,specificReservationRequired,shareSettings.shareType,status)"]
```

### 2. Inspect Reservation Details & Capacity Metrics

```bash
gcloud compute reservations describe {reservation_name} \
  --zone={zone} \
  --project={project_id}
```

*(Note: Dense accelerator reservations backed by `aggregateReservation` leave `specificReservation.*` columns blank in `list` and expose `aggregateReservation.totalResources` and `aggregateReservation.inUseResources` via `describe`.)*

### 3. Create a New On-Demand Reservation

> [!IMPORTANT]
> Creating a reservation immediately incurs billing charges. Always obtain explicit human approval before executing `gcloud compute reservations create`.

```bash
gcloud compute reservations create {reservation_name} \
  --project={project_id} \
  --zone={zone} \
  --vm-count={vm_count} \
  (--machine-type={machine_type} | --source-instance-template={template_name}) \
  [--min-cpu-platform={min_cpu_platform}] \
  [--accelerator=count={gpu_count},type={gpu_type}] \
  [--local-ssd=interface={nvme|scsi}] \
  [--require-specific-reservation] \
  [--share-setting=projects --share-with={consumer_project_ids}]  # up to 100 consumer projects in the same org (excluding the host project)
```

### 4. Update or Resize an Existing Reservation

Resizing capacity (`--vm-count`) and modifying shared consumer projects are
mutable in place after obtaining explicit human approval (`--share-with`,
`--add-share-with`, and `--remove-share-with` accept up to 100 consumer project
IDs or project numbers in the same organization excluding the host project
itself). Hardware attributes (`machineType`, `minCpuPlatform`, `accelerator`,
`localSsd`, `zone`, and `specificReservationRequired`) are immutable after
creation and require recreating the reservation.

```bash
gcloud compute reservations update {reservation_name} \
  --project={project_id} \
  --zone={zone} \
  [--vm-count={new_vm_count}] \
  [--add-share-with={project_ids_or_numbers} | --remove-share-with={project_ids_or_numbers}]
```

### 5. Delete an Unused On-Demand Reservation (Resource Teardown)

To stop ongoing billing for an unused On-Demand reservation, delete it after obtaining explicit human approval (note: deletion fails if the reservation is attached to a resource-based Committed Use Discount where `commitment` is set—which must be swapped via `gcloud beta compute commitments update-reservations`—or if a targeted reservation with `specificReservationRequired: true` still has `inUseCount > 0`; the command also prompts interactively unless `--quiet` is passed):

```bash
gcloud compute reservations delete {reservation_name} \
  --zone={zone} \
  --project={project_id}
```

---

## Capacity Utilization Analysis

When inspecting reservation output, verify that the reservation `status` is `READY` or `UPDATING` (exclude reservations in `CREATING` or `DELETING` states) and calculate available capacity using the following fields:

> 其余上游内容见 references/overflow.md。
