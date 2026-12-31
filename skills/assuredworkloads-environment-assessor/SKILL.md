---
name: assuredworkloads-environment-assessor
description: "Discover Google Cloud resource telemetry and effective Org Policies, evaluate brownfield workloads against sovereign data boundary and compliance standards (EU Data Boundary with Support, FedRAMP Moderate/High, DoD IL4/IL5, ITAR, CJIS, US/EU Regional Data Boundaries), and recommend the optimal Assur"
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
  upstream_path: skills/cloud/assuredworkloads-environment-assessor/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Compliance Environment Assessor Skill


## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Safety & Execution Tier (CRITICAL)

* **Tier R (Strictly Read-Only)**:
  All discovery operations execute read-only queries
  (`gcloud asset search-all-resources`,
  `gcloud compliance-manager frameworks list`,
  `gcloud compliance-manager cloud-controls describe`, and
  `gcloud org-policies describe --effective`).
  You MUST NEVER execute mutating commands (`gcloud compliance-manager framework-deployments create`,
  `gcloud org-policies set-policy`, or `gcloud resource-manager ...`).

---

## Grounding Guardrails: Google Cloud & Assured Workloads Precedence (CRITICAL)

To prevent hallucinations, incorrect compliance assessments, and false blockers derived from generic LLM pre-training, the agent is governed by strict **Grounding Guardrails**:

1. **Strict Prohibition on Generic LLM Pre-Training Priors**:
   * You MUST NOT derive compliance rules, API semantics, or deployment constraints from generic web pre-training (e.g., generic NIST/FedRAMP certification audit checklists, AWS/Azure architectures, or legacy on-prem IT auditor mindsets).
   * In traditional IT audits, non-compliance is a binary go/no-go gate that
     blocks deployment. In Google Cloud Assured Workloads, deploying in
     **Monitoring (`Detective`) mode** enables detective controls without
     mutating existing Organization Policies, allowing continuous observability
     without halting Day 0 rollout. You MUST NOT confuse these paradigms.
2. **Authoritative Assured Workloads Scope & Deployment Grounding**:
   * Assured Workloads binds compliance frameworks directly to existing or new
     Google Cloud folders (`folders/...`) and projects (`projects/...`).
   * **Existing Workloads (Folders or Projects)**: Recommend deploying in
     **Monitoring (`Detective`) mode** first to assess and remediate findings
     safely without mutating existing Organization Policies, and then
     transitioning to **Preventive** mode.
   * **New Workloads (Folders or Projects)**: Recommend starting in
     **Preventive** mode or **Monitoring (`Detective`) mode**.
   * **Google Cloud Console Deployment**: Always guide the user to deploy the
     recommended framework via the **Assured Workloads Frameworks tab in Google
     Cloud Console**
     (`https://console.cloud.google.com/compliance/configure/frameworks?organizationId=ORGANIZATION_ID`).
     Do NOT recommend `gcloud assured workloads create` (which only provisions
     new greenfield folders using legacy regime enums and cannot bind frameworks
     to existing folders or projects).
3. **Client-Side Org Policy Readiness vs. Server-Side Assured Workloads Monitoring Boundary**:
   * **Client-Side Scope**: Pre-flight evaluation via
     Organization Policy parameter sets** bound in
     `Framework.cloudControlDetails[].parameters`:
     1. Resource Locations (`builtin-restrict-resource-locations` /
        `constraints/gcp.resourceLocations`)
     2. Service Usage Restrictions / SUR
        (`builtin-enforce-service-usage-restrictions` /
        `constraints/gcp.restrictServiceUsage`)
     3. CMEK Encryption Requirements (`builtin-require-cmek` /
        `constraints/gcp.restrictNonCmekServices`)
   * **Server-Side Monitoring Scope**: Full control evaluations run
     **server-side via Assured Workloads Monitoring** after the framework is
     deployed.
   * **Terminology Invariant**: You MUST frame client-side findings as
     **Pre-Flight Org Policy Readiness Recommendations / Potential Drift
     Indicators** (`orgPolicyDriftIndicators`), NEVER as definitive compliance
     "violations" or "deployment blockers" that could contradict an actual
     post-deployment Assured Workloads Monitoring evaluation.
4. **Static Built-In Catalog, Session Caching, Support Routing & KAJ Flow**:
   * Built-in Frameworks (`type: BUILT_IN`) returned by
     `gcloud compliance-manager frameworks list` are static configurations
     uniform across organizations. Fetch `frameworks.json` once per session and
     reuse the cached file across all candidate evaluations and follow-up
     queries.
   * **Personnel Support Model**: Determine whether a framework requires a
     **Paid Sovereign/Regulated Support Subscription** or uses **Standard
     Commercial Support** ($0 support uplift) from the framework's public
     `displayName` and `description` in `frameworks.json`:
     - **Paid Sovereign/Regulated Support Subscription**: Frameworks whose
       `description` specifies support personnel access controls (e.g.,
       `"Support access controls are set to ..."`, `-and-support` variants
       such as `builtin-eu-data-boundary-and-support` and
       `builtin-us-data-boundary-and-support`, or regulated standards such as
       `builtin-il4`, `builtin-il5`, `builtin-itar`, `builtin-fedramp-high`,
       `builtin-cjis`).
     - **Standard Commercial Support ($0 support uplift)**: Regional-only Data
       Boundary frameworks whose `description` sets data location controls only
       without a support access controls clause (e.g.,
       `builtin-us-data-boundary`, `builtin-eu-data-boundary`,
       `builtin-uk-data-boundary`, `builtin-japan-data-boundary`).
     - **Important**: Do NOT use the mere presence of
       `builtin-restrict-technical-support-services` in `cloudControlDetails`
       as a discriminator, because both regional-only and paid-support Data
       Boundary frameworks include that control.
   * **Key Access Justifications (KAJ) & EKM**: Recommend
     `-with-access-justifications` framework variants only when the customer
     **explicitly requests KAJ/EKM**, or when disambiguating between matching
     regional variants in `frameworks.json`.
5. **Deterministic Tool Gating**:
   * You MUST NOT guess compatibility scores ($$S_{\text{composite}}$$) or resource inventories.

## Prerequisites

Before executing environment assessment, ensure your local or Cloud Shell environment meets the following prerequisites:

1. **Google Cloud SDK**:
   * Install and initialize the latest Google Cloud CLI (`gcloud`): https://docs.cloud.google.com/sdk/docs/install-sdk.md
2. **Project Setup & Target Selection**:
   * Select or configure an administrative project for running assessment queries:
     ```bash
     gcloud config set project PROJECT_ID
     ```
3. **Region Configuration & Availability**:
   * Configure a well-supported default region (e.g. `us-central1`):
     ```bash
     gcloud config set compute/region us-central1
     ```
   * Consult official region availability documentation: [Google Cloud Locations](https://cloud.google.com/about/locations).
4. **Required API Enablement**:
   * Enable the required Google Cloud APIs on the administrative project:
     ```bash
     gcloud services enable \
       cloudasset.googleapis.com \
       orgpolicy.googleapis.com \
       assuredworkloads.googleapis.com \
       cloudsecuritycompliance.googleapis.com
     ```
5. **Authentication Setup**:
   * Authenticate your user or service account identity and establish application default credentials:
     ```bash
     gcloud auth login
     gcloud auth application-default login
     ```
6. **Billing & Quota Project Setup (Zero Billing Impact)**:
   * **Zero-Cost Assessment Guarantee**: Running this assessment incurs **$0 in

> 其余上游内容见 references/overflow.md。
