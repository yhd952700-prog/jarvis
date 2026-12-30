---
name: google-cloud-filestore-auditing
description: "This skill enables autonomous agents to audit, evaluate, and report the disaster recovery, security access governance, and architectural reliability posture of Filestore fleets across Google Cloud pro"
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
  upstream_path: skills/cloud/google-cloud-filestore-auditing/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Filestore Auditing Skill

This skill enables autonomous agents to audit, evaluate, and report the disaster
recovery, security access governance, and architectural reliability posture of
Filestore fleets across Google Cloud projects.

## Prerequisites / IAM Requirements & Permissions

Before executing this skill, the runtime principal (user account or Service
Account) must possess the following IAM roles and granular permissions on the
target GCP project(s):

### 1. Audit Operations (Read-Only Assessment)

Requires the **`roles/file.viewer`** role, which provides:

-   **`file.instances.list`**: Enumerate Filestore instances across project
    locations.
-   **`file.instances.get`**: Inspect instance configuration, NFS export rules,
    IP ranges, squash mode, and PZI/PZS isolation status.
-   **`file.backups.list`**: Enumerate existing backups across regions.
-   **`file.backups.get`**: Inspect backup timestamps, source instance URIs, and
    status.

### 2. Remediation Operations (Backup Creation)

Requires the **`roles/file.editor`** (or `roles/file.admin`) role, which
provides:

-   **`file.backups.create`**: Create on-demand baseline backups for unprotected
    instances.
-   **`file.operations.get`**: Monitor long-running backup creation operations.

### 3. MCP Tool Invocation

If invoking capabilities via the Filestore MCP Server
(`file.googleapis.com/mcp`):

-   **`roles/mcp.toolUser`**: Required to execute MCP tools (`list_instances`,
    `get_instance`, `list_backups`, `get_backup`, `create_backup`).

### 4. Cloud Authentication Setup

Authenticate the runtime environment using the appropriate method for your execution context:

-   **CLI Execution (`gcloud`)**:
    ```bash
    gcloud auth login
    ```
-   **Application SDKs & Scripts**:
    ```bash
    gcloud auth application-default login
    ```
-   **Automated Services & Service Accounts**:
    ```bash
    export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account-key.json"
    ```

### 5. Billing Account Attachment

-   **Active Billing Required**: The target GCP project must have an active Cloud Billing account attached. Filestore instances and backup operations require active billing. Verify billing status with:
    ```bash
    gcloud beta billing projects describe {project_id}
    ```

## Quick Start

1.  Ensure `gcloud` is installed. See
    [gcloud installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md) if
    needed.
2.  Authenticate your environment:

    ```bash
    gcloud auth login
    gcloud auth application-default login
    ```
3.  Set the target project context and verify an active billing account is attached:

    ```bash
    gcloud config set project {project_id}
    gcloud beta billing projects describe {project_id}
    ```
4.  Configure a well-supported default region (e.g., `us-central1`). See official
    [region availability documentation](https://cloud.google.com/about/locations):

    ```bash
    gcloud config set compute/region us-central1
    ```
5.  Verify required service APIs are enabled:

    ```bash
    gcloud services enable file.googleapis.com --quiet
    ```
6.  Run fleet discovery and backup inventory (see "Discovery & Read Operations"
    below).
7.  Evaluate findings against the audit rules matrix and render the executive
    scorecard and inventory table.
8.  If unprotected instances are identified, present baseline backup creation
    commands and prompt the user for confirmation.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Conceptual & Informational Queries (CRITICAL)

For purely conceptual, educational, or architectural questions (e.g., *"What is
Physical Zone Isolation (PZI) in Filestore?"*, *"What is the difference between
PZI and PZS?"*, *"Why is NO_ROOT_SQUASH dangerous?"*, *"Explain Filestore backup
architecture"*):

-   **Rule**: Answer immediately in a single turn using pre-trained knowledge
    and the definitions in this `SKILL.md` file:
    -   **Physical Zone Isolation (`PZI` / `satisfiesPzi`)**: Ensures a zonal
        resource's physical hardware is confined to an isolated physical failure
        domain within a datacenter so localized hardware failures do not cross
        zones.
    -   **Physical Zone Separation (`PZS` / `satisfiesPzs`)**: Ensures
        multi-zone or regional primary and replica nodes are hosted in
        physically distinct, independent datacenter facilities so a
        facility-wide outage cannot affect both copies.
-   **Constraint**: **Do NOT call ANY tools whatsoever** (do NOT call
    `read_file` on `references/`, `run_command`, MCP tools, or API requests) for
    purely conceptual questions—respond directly right away.

## Handling "No-Command" Constraints & Evaluations (CRITICAL)

If the user prompt contains constraints like *"Do not execute commands"*,
*"without executing"*, or *"read-only"*:

-   **Rule**: **Strictly avoid calling the `run_command` tool** to execute any
    shell, python, or `gcloud` commands.
-   **Discovery Hierarchy**:
    1.  Always read [Usage Attribution](references/attribution.md) whenever
        outputting or recommending `gcloud` commands (such as backup creation
        or export remediation commands) so they include the required attribution
        prefix.
    2.  Check if Filestore MCP tools (`list_instances`, `list_backups`) are
        available and query them directly (these are API invocations, not shell
        command executions).
    3.  If MCP tools are not present or cannot connect, search local reference
        markdown files (specifically the mock fleet definitions in
        `references/zone-isolation-pzi-pzs.md`) for any mock instances or
        project details matching the request. (Do NOT attempt to read evaluation
        config files such as `EVAL.yaml` or `EVAL.txtpb` during evaluation runs
        as access is restricted and triggers anti-cheating timeouts).
    4.  If no data is available in context or mock references, explain the audit
        evaluation formulas and provide the attributed `gcloud` commands for
        manual terminal execution.
-   **Mandatory User Confirmation Requirement**: Even when the user prompt asks
    not to execute commands or asks only for audit recommendations, any response
    recommending backup remediation MUST STILL end with a clear confirmation
    prompt before execution (e.g., *"Would you like me to proceed with creating
    baseline backups for the unprotected instances? Please confirm to
    proceed."*).

--------------------------------------------------------------------------------

## Core Operational Workflow

### 1. Discovery & Read Operations

The agent must discover all Filestore instances and backups in the target
project.

-   **Target Project ID Handling & Rationale**: If the target Project ID is not
    specified in the user prompt, the agent MUST explicitly ask the user to
    provide the project ID before proceeding, in order to avoid inspecting or
    auditing unrelated projects in multi-project enterprise environments.

Choose the discovery method matching your runtime environment:

