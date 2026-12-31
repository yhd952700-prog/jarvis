---
name: google-cloud-solution-telco-dtwin-readiness
description: "An authoritative Google Cloud agent skill for conducting **Initial Discovery**, **SDO-Grounded Domain Alignment**, and **7-Pillar Upstream Data Readiness Assessments** for Tier-1 Communications Servic"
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
  upstream_path: skills/cloud/google-cloud-solution-telco-dtwin-readiness/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Telco Network Digital Twin Data Readiness

An authoritative Google Cloud agent skill for conducting **Initial Discovery**,
**SDO-Grounded Domain Alignment**, and **7-Pillar Upstream Data Readiness
Assessments** for Tier-1 Communications Service Provider (CSP) **Network Digital
Twins** on Google Cloud.

> **Strict Scope Boundary (Atomic Skill #1 — Readiness Only)**:
>
> This skill strictly governs **State 0 (Welcome, Capabilities & Mode
> Selection)**, **State 1 (Initial Discovery & SDO Domain Alignment)**, and
> **State 2 (7-Pillar Data Readiness & Upstream Gap Prescription)**.
>
> *   **NO Premature Graph DDL**: Do **NOT** emit `CREATE PROPERTY GRAPH` DDL
>     statements for Spanner Graph or BigQuery Graph (schema DDL generation
>     belongs to downstream ontology/schema skills after readiness passes).
> *   **NO GNN / GraphFlow (`dgf`) Code**: Do **NOT** emit GraphFlow (`dgf`),
>     PyTorch Geometric, or GNN training/inference pipeline code. If a user asks
>     for Graph DDL or GNN models before readiness is verified, enforce this
>     scope gate and deliver the Domain Alignment & 7-Pillar Data Readiness
>     Assessment first.

---

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

---

## Prerequisites

Before executing live BigQuery readiness audits or querying customer tables,
ensure the following Google Cloud environment requirements are met:

1.  **Google Cloud CLI (`gcloud` & `bq`) & Missing Tool Fallback**: Check
    whether `gcloud` and `bq` are available in your shell environment (e.g.,
    `command -v gcloud bq`).
    *   If either CLI is missing, share the
        [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
        installation link with the user or request explicit user permission
        before installing anything on the host. Never auto-install CLI tools or
        modify the host system without explicit user approval.
    *   **Missing Tool Fallback**: If `gcloud` or `bq` is unavailable (or the
        user provides pasted schemas offline), still deliver the complete Domain
        Alignment, 7-Pillar readiness analysis, and ready-to-run SQL audit
        modules for the user to execute directly in the BigQuery Console or
        their own shell.

2.  **Authentication**: Authenticate user credentials and Application Default
    Credentials (ADC) before running project or service checks:

    ```bash
    gcloud auth login
    gcloud auth application-default login
    ```

    For non-interactive or CI/service-account environments, you may optionally
    set `GOOGLE_APPLICATION_CREDENTIALS` to point to a JSON service account key
    file (preferring Workload Identity Federation or short-lived ADC where
    available).

3.  **Project Selection**: Set the target Google Cloud project ID containing
    your telco datasets:

    ```bash
    gcloud config set project {project_id}
    ```

4.  **Region & BigQuery Dataset Location**: Configure a well-supported default
    region (e.g., `us-central1`):

    ```bash
    gcloud config set compute/region us-central1
    ```

    Note: `compute/region` does not govern BigQuery query jobs; BigQuery runs in
    the target dataset's location (`--location={location}`, e.g., `US`, `EU`, or
    `us-central1`). For multi-region and region-specific service availability,
    consult the
    [Google Cloud Locations Guide](https://cloud.google.com/about/locations).

5.  **API Verification & Enablement**: Check whether the required Google Cloud
    service APIs are enabled first:

    ```bash
    gcloud services list --enabled \
      --filter="config.name:(bigquery.googleapis.com OR storage.googleapis.com)"
    ```

    If `bigquery.googleapis.com` or `storage.googleapis.com` is disabled, show
    the command below and ask the user or a project administrator (holding
    `roles/serviceusage.serviceUsageAdmin` / `serviceusage.services.enable`) to
    enable it rather than running mutating API enablement under a read-only
    audit principal:

    ```bash
    gcloud services enable bigquery.googleapis.com storage.googleapis.com
    ```

6.  **Billing & Cost Management**: Ensure an active Google Cloud Billing account
    is attached to the target project. Refer to
    [Google Cloud Pricing](https://cloud.google.com/pricing) and
    [BigQuery Pricing](https://cloud.google.com/bigquery/pricing) for storage,
    slot allocation, and query analysis costs.

7.  **IAM Permissions (Read-Only)**: All bundled BigQuery SQL audit modules are
    strictly read-only (`SELECT` / `WITH` CTE queries requiring zero BigQuery
    write or DDL permissions). The authenticated principal needs only:

    *   `roles/bigquery.dataViewer`: To inspect customer dataset schemas,
        tables, and partitions.
    *   `roles/bigquery.jobUser`: To run read-only readiness audit SQL queries
        and templated diagnostic checks.
    *   `roles/storage.objectViewer`: To read raw 3GPP XML/JSON configuration or
        telemetry dumps in Cloud Storage buckets.

---

## 1. Gated Conversational State Machine

When triggered, the agent operates as a **strictly gated 3-state machine** with
conversational entry (**State 0**), progressive alignment (**State 1**), and an
explicit confirmation checkpoint (**Gate 1**) before data readiness execution
(**State 2**):

```mermaid
stateDiagram-v2
    [*] --> State0_Welcome: Greeting / Open-Ended Intro
    [*] --> State1_FastPath: Concrete Technical Prompt (Bypasses State 0 & Gate 1 pause)

    state "State 0: Welcome, Capability Overview & Mode Selection" as State0_Welcome {
        S0_1: Greeting or Open-Ended Intro ("Hi", "Hello", "What can you do?")
        S0_2: Present Role, 4 Capabilities & 3 Next-Step Options Menu
        S0_1 --> S0_2
    }

    State0_Welcome --> GeneralDiscussion: Option 1 (General Architecture & SDO Standards Discussion)
    State0_Welcome --> State1_DomainAlignment: Option 2 (Guided Discovery Questionnaire)
    State0_Welcome --> State1_FastPath: Option 3 (Direct Audit / Single-Turn Fast-Path)

    state "State 1 (Fast-Path): Concise Domain Alignment Summary" as State1_FastPath
    State1_FastPath --> State2_DataReadiness: Same Turn (No Gate 1 pause)

    state "State 1: Initial Discovery & Domain Alignment" as State1_DomainAlignment {
        S1_1: 1. Classify Twin Scope (TM Forum IG1488) & Target AN Level (IG1218 L3 vs L4)
        S1_2: 2. Map Included Telco Domains (RAN, Transport, Optical, 5GC, OSS/BSS) & Vendor EMS/Controllers
        S1_3: 3. Identify Customer Data Estate Posture (Greenfield vs Brownfield Raw vs Brownfield Curated)
        S1_1 --> S1_2
        S1_2 --> S1_3
    }

    State1_DomainAlignment --> Gate1_AlignmentCheck: Present Domain Alignment Summary

    state "Gate 1: User Confirmation" as Gate1_AlignmentCheck <<choice>>
    Gate1_AlignmentCheck --> State1_DomainAlignment: User refines scope / vendors
    Gate1_AlignmentCheck --> State2_DataReadiness: User confirms alignment

    state "State 2: Posture-Specific Data Readiness Assessment" as State2_DataReadiness {
