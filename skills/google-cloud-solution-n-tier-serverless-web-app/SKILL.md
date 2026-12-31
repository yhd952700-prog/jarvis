---
name: google-cloud-solution-n-tier-serverless-web-app
description: "<!-- mdlint off -->"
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
  upstream_path: skills/cloud/google-cloud-solution-n-tier-serverless-web-app/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

<!-- mdlint off -->

# Secure n-tier serverless web application with strict private application tiers

This skill guides agents through the workflow of designing and implementing a
secure serverless web application with as many architectural design layers as
specified by the user. It uses Cloud Run for the serverless layers and Cloud SQL
for PostgreSQL as the data layer. A three-tier web application might be
represented in three architectural layers: a Cloud Run presentation layer, a
Cloud Run application layer, and a Cloud SQL for PostgreSQL database layer.

The architecture enforces strict physical and network isolation across all tiers
(T1 to TN):

*   **Tier 1 presentation tier (frontend / reverse proxy)**: Public-facing UI
    rendering/gateway service (Cloud Run). Exposes the entry point via Cloud
    Load Balancing and routes requests downstream to internal tiers privately
    via Direct VPC Egress.

*   **Tier 2..N application tier (internal microservices / business logic)**:
    Private application services (Cloud Run). 100% isolated from the internet
    (Ingress: VPC-internal, `INGRESS_TRAFFIC_INTERNAL_ONLY`), reachable
    exclusively via upstream VPC routing (`egress = "ALL_TRAFFIC"` with Private
    Google Access on the subnet for `*.run.app` URLs).

*   **Data tier**: Private Cloud SQL for persistent data and Memorystore for
    Redis for caching, reachable exclusively from authorized application tiers.

## Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## General guidance to the LLM

### 1. Direct Resource Map (Zero-Search File Access)
All necessary reference architectures, HCL templates, and checklists are
co-located in this skill. Use exact relative paths from this skill folder:

| Asset Path | Purpose & Usage |
| :--- | :--- |
| `assets/main.tf` | **Single Source of Truth for Terraform (HCL)**. Contains all security boundaries, Cloud Run v2 configs, PSC endpoints, DNS private zones, and firewall rules. |
| `assets/output-template.md` | Standardized Solution Architecture report markdown structure. |
| `references/non-negotiable-architectural-rules.md` | Non-negotiable security rules, audit checklist, and product mappings. |
| `references/related-guidance.md` | Supplemental deep reference (do NOT read for standard design or IaC tasks; read only if specialized edge-case troubleshooting is explicitly required). |

- **No Directory Crawling**: Do NOT run recursive directory listing across
  workspace directories to discover these files; exact relative paths are
  already listed in the table above, and broad scans are slow on large
  workspaces.

- **No Search Thrashing on Local Files**: Do NOT run file search, content
  search, or directory listing queries to look inside `assets/main.tf`. Read the
  file directly once and reuse the context to avoid redundant search turns.

- **No Redundant Skill Searches**: Do NOT search for additional serverless or
  n-tier architecture skills while executing this skill.

### 2. Direct Inline Generation (No Subagent Delegation)

- Perform all architecture compilation, Terraform drafting, `gcloud` command
  assembly, and validation script generation **directly in the primary
  conversation**.

- Do **NOT** invoke subagents to research external GitHub
  Terraform modules, probe environment configs, or draft reports. All required
  patterns are fully contained in `assets/main.tf` and `references/`.

### 3. One-Shot Clean Artifact Writing

- Generate complete, fully-rendered, and valid HCL blocks and Markdown reports
  in a single file write.

- Avoid leaving placeholders or malformed code fences that require multi-turn
  search-and-patch edit loops.

- **No Unpopulated Placeholders**: When embedding code or scripts inside
  architecture reports (e.g., Section 6 of `assets/output-template.md`), always
  inline the actual complete Terraform code, gcloud commands, and validation
  script code. Never output literal template placeholder comments (e.g., `#
  [Paste of main.tf file contents]`).

- **In-Response Direct Rendering (Mandatory)**: Whenever Terraform code,
  deployment scripts, or architecture reports are requested or generated (e.g.,
  "provide a design and Terraform code", "generate IaC"), you **MUST print the
  complete generated ```terraform ... ``` HCL code block and full solution
  report directly in your chat response text**, in addition to writing them to
  files on disk. Never output only an architectural design summary or file links
  when code is requested; automated evaluation frameworks evaluate the raw
  response text and fail all code assertions if the ```terraform``` code block
  is missing from the message.

### 4. Technical Completeness Checklist

- When providing a concise architecture summary or security checklist (e.g.,
  when instructed not to generate full IaC), you MUST explicitly include the
  following technical specifications:

    - For regional load balancer deployments: regional proxy-only subnet purpose
      (`REGIONAL_MANAGED_PROXY`) and `network` parameter on regional forwarding
      rules.

    - Cloud SQL PostgreSQL version (`POSTGRES_18`), Edition (`Enterprise
      Edition`), High Availability (`Regional HA`), and Private Service Connect
      (`psc_enabled = true`).

    - Cloud NGFW Firewall Policies:
        - MUST configure explicit Cloud NGFW network firewall policies
          (`google_compute_network_firewall_policy`,
          `google_compute_network_firewall_policy_association`, and
          `google_compute_network_firewall_policy_rule` with `enable_logging =
          var.enable_monitoring`) rather than legacy `google_compute_firewall`.

        - Enforce default egress deny (`0.0.0.0/0`).
        - Allow frontend egress to backend / PGA VIPs.
        - Allow backend database egress explicitly permitting TCP port `443` to
          Private Google Access VIPs (`199.36.153.4/30 / 199.36.153.8/30`) in
          addition to TCP ports `5432` (direct PostgreSQL) and `3307` (Cloud SQL
          Language Connectors and Auth Proxy) so the Cloud SQL Auth Proxy
          sidecar can query `sqladmin.googleapis.com` on startup for IAM
          certificate exchange.

## Workflow

> [!TIP]
> **Optional MCP Server Integration**: If your AI coding client supports the
> **Model Context Protocol (`MCP`)**, you can connect the
> [Google Developer Knowledge MCP
> Server](https://developers.google.com/knowledge/mcp)
> (`https://developerknowledge.googleapis.com/mcp`) to dynamically query
> real-time Google Cloud documentation (`cloud.google.com/docs`) alongside this
> skill's offline knowledge base (`references/related-guidance.md`).

The solution design and implementation workflow is divided into the following
phases:

*   **Phase 1: Requirements discovery and analysis**: Analyze the workload's
    requirements, constraints, dependencies, and current state.

*   **Phase 2: Solution design & IaC drafting**: Build a technology stack,
    architecture, and deployment configuration for the workload. **IMPORTANT:
    You should offer to generate the complete Terraform code (based on
    `assets/main.tf` and adhering to all Phase 3 specifications) alongside the
    solution architecture during this phase.** This allows the user to
    immediately review and iteratively modify the code as the conversation
