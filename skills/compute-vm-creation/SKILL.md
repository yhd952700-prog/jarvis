---
name: compute-vm-creation
description: "This skill provides an interactive, intent-based experience for provisioning standalone Google Compute Engine VM and bare metal (`-metal`) instances. It supports users ranging from beginners asking to"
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
  upstream_path: skills/cloud/compute-vm-creation/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compute Engine VM Creation

This skill provides an interactive, intent-based experience for provisioning
standalone Google Compute Engine VM and bare metal (`-metal`) instances. It
supports users ranging from beginners asking to "create a VM" to cloud engineers
requiring customized infrastructure, mapping natural language intents to secure
Compute Engine configurations grounded in the Golden Path.

> **MCP Tools:** `list_instances`, `create_instance`, `get_instance_basic_info`,
> `delete_instance`, `get_zone_operation`, `list_machine_types`,
> `list_accelerator_types`, `list_images`

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md). Never include attribution
environment variables or `User-Agent` tags in generated scripts, Terraform, or
copy-pasteable commands shown to the user.

---

## Prerequisites

Ensure the following setup requirements are met before provisioning instances.
Any host modifications (such as installing or updating the `gcloud` CLI,
installing or configuring the Google Compute Engine MCP server, or modifying
local environment configuration) must be explicitly approved by the user before
execution.

- **Cloud SDK Installation**: Verify `gcloud` is installed (`gcloud --version`,
  Google Cloud SDK >= 480.0.0) only when executing live CLI commands. If
  missing or outdated, ask the user for explicit approval before installing or
  updating via
  [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
- **Compute Engine MCP Server**: For direct MCP tool execution
  (`list_instances`, `create_instance`, `get_instance_basic_info`,
  `delete_instance`, `get_zone_operation`, `list_machine_types`,
  `list_accelerator_types`, `list_images`), check whether the Compute Engine MCP
  tools are loaded in your active tool declarations, or ask the user for
  approval to configure the server following
  [Use the Compute Engine MCP server](https://docs.cloud.google.com/compute/docs/use-compute-engine-mcp.md).
- **Billing Account**: Confirm the target Google Cloud project has an active
  billing account linked (required even when using
  [Google Cloud Free Tier](https://docs.cloud.google.com/free/docs/free-cloud-features.md)
  resources).
- **Authentication**: Authenticate your environment for CLI execution
  (`gcloud auth login`), application/MCP SDKs
  (`gcloud auth application-default login`), or service account credentials
  (`GOOGLE_APPLICATION_CREDENTIALS`).
- **Project Selection & API Enablement**: Set the target project and enable the
  Compute Engine API:
  ```bash
  gcloud config set project {project_id}
  gcloud services enable compute.googleapis.com
  ```
- **Required IAM Roles**:
  - **Caller Roles**: `roles/compute.instanceAdmin.v1` (to create and manage
    instances), `roles/iam.serviceAccountUser` (to attach
    `{custom_service_account}`), and `roles/mcp.toolUser` when invoking the
    Compute Engine MCP server.
  - **IAP SSH/RDP Access for Private (`--no-address`) VMs**: Connecting via
    `gcloud compute ssh {vm_name} --zone={zone} --tunnel-through-iap` requires
    `roles/iap.tunnelResourceAccessor` plus a VPC firewall rule allowing TCP
    `22` (or `3389` for RDP) from IAP's forwarding range `35.235.240.0/20` (see
    [Use IAP for TCP forwarding](https://docs.cloud.google.com/iap/docs/using-tcp-forwarding.md)).
  - **Custom VM Service Account Setup**: Fresh projects only contain the default
    Compute Engine service account. If `{custom_service_account}` does not yet
    exist, create a dedicated least-privilege service account first (seeking
    user approval before granting IAM bindings):
    ```bash
    gcloud iam service-accounts create {sa_name} \
      --project={project_id} \
      --display-name="{sa_display_name}"
    gcloud projects add-iam-policy-binding {project_id} \
      --member="serviceAccount:{sa_name}@{project_id}.iam.gserviceaccount.com" \
      --role="roles/logging.logWriter"
    gcloud projects add-iam-policy-binding {project_id} \
      --member="serviceAccount:{sa_name}@{project_id}.iam.gserviceaccount.com" \
      --role="roles/monitoring.metricWriter"
    ```

---

## Workflow

> 其余上游内容见 references/overflow.md。
