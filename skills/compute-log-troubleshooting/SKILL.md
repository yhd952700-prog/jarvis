---
name: compute-log-troubleshooting
description: "This skill diagnoses and resolves in-guest Google Compute Engine virtual machine (VM) issues across **Out-of-Memory (OOM) exhaustion**, **authorization and OAuth access scope failures**, **full disks"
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
  upstream_path: skills/cloud/compute-log-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine VM log troubleshooting and observability

This skill diagnoses and resolves in-guest Google Compute Engine virtual machine
(VM) issues across **Out-of-Memory (OOM) exhaustion**, **authorization and OAuth
access scope failures**, **full disks (`ENOSPC`) and filesystem expansion**, and
**boot, startup script, Ops Agent, and SSH connectivity errors**. It encodes the
exact Cloud Logging schemas, serial console fallbacks, and hardware and OS
nuances where default troubleshooting queries silently return empty results or
fail.

> **MCP Tools:** `get_instance_basic_info`, `list_instances`,
> `list_instance_attached_disks`, `get_disk_basic_info`, `stop_instance`,
> `set_instance_machine_type`, `start_instance`, `get_zone_operation`

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or Model Context
Protocol (MCP) command, you MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites and environment setup

Any command that mutates state requires explicit user approval before execution.
For example, get approval before running commands that install `gcloud`,
configure MCP servers, enable APIs, stop or resize VMs, create snapshots, resize
disks, update metadata or access scopes, or change Identity and Access
Management (IAM) bindings.

1. **Google Cloud CLI (`gcloud`)**: Before running `gcloud` commands in a
   terminal, run `gcloud version` to verify the command-line interface (CLI) is
   installed (skip this when answering conceptual questions or providing
   copy-pasteable commands only). If `gcloud` is missing, notify the user that
   `gcloud` is required for CLI execution, provide copy-pasteable commands, and
   ask before installing via
   [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
2. **Remote MCP servers and capability boundaries**: Check whether these MCP
   tools are already available in your active session before suggesting setup,
   and ask for user approval before modifying MCP client configuration:
   - **Compute Engine** (MCP server endpoint:
     `https://compute.googleapis.com/mcp`): Configure per
     [Use the Compute Engine MCP server](https://docs.cloud.google.com/compute/docs/use-compute-engine-mcp.md);
     see [Compute Engine MCP reference](https://docs.cloud.google.com/compute/docs/reference/mcp.md).
     For VM troubleshooting, the MCP server exposes tools such as
     `get_instance_basic_info` (resolves VM `name` to numeric `id`, `status`,
     `machineType`), `list_instances`, `list_instance_attached_disks`,
     `get_disk_basic_info`, `stop_instance`, `set_instance_machine_type`,
     `start_instance`, and `get_zone_operation` (no `get_instance` or
     `list_zone_operations` tools exist). `get_instance_basic_info` omits
     `serviceAccounts` (and OAuth `scopes`), `metadata`, `networkInterfaces`,
     and `scheduling`, and Compute Engine has no MCP tools for
     `get-serial-port-output`, `disks resize`, or `snapshots create`—route those
     to `gcloud` or REST.
   - **Cloud Logging** (MCP server endpoint:
     `https://logging.googleapis.com/mcp`): Configure per
     [Use the Cloud Logging remote MCP server](https://docs.cloud.google.com/logging/docs/use-logging-mcp.md);
     see [Cloud Logging MCP reference](https://docs.cloud.google.com/logging/docs/reference/v2_mcp/mcp.md).
     The server exposes tools such as `list_log_entries` and `list_log_names`
     (no `list_monitored_resource_descriptors` tool exists). `list_log_entries`
     requires `"resourceNames": ["projects/{project_id}"]` (never `"projects"`)
     and supports **only one project per call**.
   - **Cloud Monitoring** (MCP server endpoint:
     `https://monitoring.googleapis.com/mcp`): Configure per
     [Use the Cloud Monitoring remote MCP server](https://docs.cloud.google.com/monitoring/docs/use-monitoring-mcp.md);
     see [Cloud Monitoring MCP reference](https://docs.cloud.google.com/monitoring/api/ref_v3_mcp/mcp.md).
     The server exposes tools such as `list_timeseries`, `query_range`, and
     `list_metric_descriptors` (plural—no singular `get_metric_descriptor`
     tool).
3. **Authentication**: Authenticate via `gcloud auth login` (CLI),
   `gcloud auth application-default login` (Application Default Credentials for
   SDKs and MCP), or `GOOGLE_APPLICATION_CREDENTIALS` (service account key or
   Workload Identity).
4. **Project, region, billing, and API enablement**: Ask the user for
   `{project_id}`, `{region}`, and `{zone}` if not provided. Pass `--project`
   and `--zone` per command for read-only diagnostics, and request user approval
   before modifying `gcloud` config defaults or enabling APIs:
   ```bash
   gcloud config set project {project_id}
   gcloud config set compute/region {region}
   gcloud config set compute/zone {zone}
   gcloud services enable compute.googleapis.com logging.googleapis.com monitoring.googleapis.com telemetry.googleapis.com
   ```
   *Note: Target projects require an active billing account (even when using
   [Google Cloud Free Tier](https://docs.cloud.google.com/free/docs/free-cloud-features.md)
   resources). `logging.googleapis.com`, `monitoring.googleapis.com`, and
   `telemetry.googleapis.com` are typically enabled on new projects (verify
   `telemetry.googleapis.com` on existing projects when ingesting OpenTelemetry
   Protocol (OTLP) telemetry). Always use the existing VM's region and zone; for
   new test or rescue resources with no location specified, ask for the user's
   location and select a nearby region from
   [Google Cloud locations](https://cloud.google.com/about/locations) (using a
   broadly supported region such as `us-central1` only as an example fallback,
   noting preview features are often restricted to `global` or `us-central1`).*
5. **Required IAM roles**:
   - **Read-only diagnostics**: `roles/compute.viewer` (VM config and
     `get-serial-port-output`), `roles/logging.viewer` (or
     `roles/logging.privateLogViewer` for Data Access audit logs), and
     `roles/monitoring.viewer`.
   - **Remote MCP access**: `roles/mcp.toolUser` (plus `roles/logging.admin` and
     `roles/monitoring.admin` where required by remote Logging and Monitoring
     OAuth scopes; see the MCP setup guides above).
   - **Remediation (after user confirmation)**: `roles/compute.instanceAdmin.v1`
     (plus `roles/iam.serviceAccountUser` when updating access scopes or service
     accounts), resource-scoped IAM admin roles (`roles/secretmanager.admin` or
     `roles/storage.admin` bound on the specific secret or bucket), and
     project-level `roles/resourcemanager.projectIamAdmin` only when modifying
     project-level IAM bindings (such as granting `roles/logging.logWriter`).

## Core diagnostic workflow and empty-logs decision tree

### 1. Mode-aware intake and constraint handling

> 其余上游内容见 references/overflow.md。
