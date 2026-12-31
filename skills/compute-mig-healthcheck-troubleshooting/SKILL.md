---
name: compute-mig-healthcheck-troubleshooting
description: "This skill diagnoses and resolves health check failures (`UNHEALTHY`, `TIMEOUT`, `UNKNOWN`) and destructive autohealing recreate loops in Google Compute Engine **Managed Instance Groups (MIGs)**. It e"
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
  upstream_path: skills/cloud/compute-mig-healthcheck-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine Managed Instance Group (MIG) Health Check Troubleshooting

This skill diagnoses and resolves health check failures (`UNHEALTHY`, `TIMEOUT`,
`UNKNOWN`) and destructive autohealing recreate loops in Google Compute Engine
**Managed Instance Groups (MIGs)**. It enforces a safety-first workflow that
pauses autohealing without breaking autoscaled MIGs, separates MIG health-state
event logs from per-probe transition logs, verifies Load-Balancer-specific
Google probe source CIDRs and firewall target bindings, protects shared Load
Balancer health checks from blast-radius threshold changes, and tunes startup
initialization delays.

> **MCP Tools:** `get_instance_group_manager_basic_info`,
> `list_instance_group_managers`, `list_managed_instances`,
> `list_instance_templates`, `get_instance_template_basic_info`,
> `get_instance_template_properties`, `get_instance_basic_info`,
> `list_instances`

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

---

## Prerequisites & Environment Setup

Any host, project, IAM, logging, firewall, health check, or MIG modifications
(installing `gcloud`, configuring MCP, enabling APIs or Log Analytics, creating
or updating firewall rules or health checks, pausing or restoring autohealing,
or deleting resources) must be explicitly approved by the user before execution.

1. **Google Cloud SDK**: Verify `gcloud` is installed (`gcloud --version`). If
   missing or outdated, seek user approval before installing via
   [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
2. **Compute Engine MCP Server & Capability Boundary**:
   - The Compute Engine MCP server
     ([Use the Compute Engine MCP server](https://docs.cloud.google.com/compute/docs/use-compute-engine-mcp.md))
     exposes read-only **zonal** MIG, instance, and template discovery tools
     (`get_instance_group_manager_basic_info`, `list_instance_group_managers`,
     `list_managed_instances`, `list_instance_templates`,
     `get_instance_template_basic_info`, `get_instance_template_properties`,
     `get_instance_basic_info`, `list_instances`) and requires
     `roles/mcp.toolUser`.
   - **When to Use MCP**: Use `list_managed_instances` on a **zonal** MIG to
     inspect `.compute.v1.ManagedInstance` fields (`instanceStatus`,
     `currentAction`, and `instanceHealth[].detailedHealthState`), and use
     `get_instance_template_properties` to inspect the template's network `tags`
     and `service_accounts` before verifying VPC firewall rules.
   - **Critical Routing Rule**: `get_instance_group_manager_basic_info` requires
     a single `zone` (no regional MIG RPCs exist in Compute Engine MCP) and
     returns `InstanceGroupManagerBasicInfo` (`name`, `id`, `instance_template`,
     `target_size`, `status`), which **omits `autoHealingPolicies`,
     `instanceLifecyclePolicy` (`defaultActionOnFailure`,
     `onFailedHealthCheck`), and `updatePolicy`**. Compute Engine MCP also has
     **no health check tools**, **no VPC firewall tools**, **no serial port
     output tools**, **no Cloud Logging tools**, and **no MIG mutation tools**.
     Always route regional MIG inspection, `autoHealingPolicies` /
     `instanceLifecyclePolicy` checks, health check read/create/update, firewall
     inspection/creation, serial port console reads, Cloud Logging / Log
     Analytics queries, and MIG updates to `gcloud` (or Compute Engine /
     Logging REST APIs).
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
   *Note: An active billing account attachment is required. Default to
   `us-central1` if unspecified, and consult
   [Google Cloud locations](https://cloud.google.com/about/locations) to verify
   regional and zonal availability.*
5. **Required IAM Roles**:
   - **Read-Only**: `roles/compute.viewer`, `roles/logging.viewer` (plus
     `roles/logging.viewAccessor` for Log Analytics, and
     `roles/bigquery.jobUser` + `roles/bigquery.dataViewer` for linked BigQuery
     datasets), and `roles/monitoring.viewer`.
   - **Remediation (Least Privilege by Resource)**:
     - `roles/compute.instanceAdmin.v1`: Pause/restore MIG autohealing and
       repairs, tune `--initial-delay`, and update MIG autohealing policies
       (`compute.instanceGroupManagers.update`). Attaching a health check to a
       MIG also requires `compute.healthChecks.use` (or
       `compute.regionHealthChecks.use` for regional health checks), which is
       **not** in `roles/compute.instanceAdmin.v1`—grant
       `roles/compute.networkAdmin` or `roles/compute.loadBalancerAdmin`
       alongside it.
     - `roles/compute.networkAdmin` (or `roles/compute.loadBalancerAdmin`):
       Create or update Compute Engine health checks and `--enable-logging`
       (`compute.healthChecks.create`/`update`,
       `compute.regionHealthChecks.create`/`update`).
     - `roles/compute.securityAdmin`: Create or update VPC firewall rules for
       probe CIDRs (`compute.firewalls.create`/`update`,
       `compute.networks.updatePolicy`). **Important**:
       `roles/compute.networkAdmin` grants only read access to firewall rules
       and **cannot** create or modify VPC firewall rules.
     - `roles/mcp.toolUser`: Invoke Compute Engine MCP tools.

---

## Step 0: Safety First — Pause Destructive Autohealing Loops

When an autohealing health check fails continuously, Compute Engine repeatedly
deletes and recreates member VMs (`compute.instances.repair.recreateInstance`),
destroying guest OS logs and triggering cascading capacity loss. Inspect and
record the MIG's pre-incident repair (`instanceLifecyclePolicy`), autohealing,
update (`updatePolicy.type`), and autoscaling policies first, then **ask user
approval** to pause autohealing safely (see
[Turn off VM repairs in a MIG](https://docs.cloud.google.com/compute/docs/instance-groups/turn-off-vm-repairs-in-mig.md)):

```sh
# Zonal MIG (replace --zone={zone} with --region={region} for Regional MIGs):
gcloud compute instance-groups managed describe {mig_name} --project={project_id} --zone={zone} \
    --format="yaml(name, targetSize, status.isStable, autoHealingPolicies, instanceLifecyclePolicy, updatePolicy.type, autoscaler.name)"
gcloud compute instance-groups managed describe {mig_name} --project={project_id} --region={region} \
    --format="yaml(name, targetSize, status.isStable, autoHealingPolicies, instanceLifecyclePolicy, updatePolicy.type, autoscaler.name)"
```

### Choose the Right Pause Flag (Autoscaler & Rolling-Update Gotchas)

> 其余上游内容见 references/overflow.md。
