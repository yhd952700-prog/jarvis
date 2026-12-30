---
name: cloud-armor-crs-rule-upgrader
description: "Upgrades Google Cloud Armor security policies from OWASP CRS 3.0 and 3.3 to OWASP CRS 4.22. Preserves signature opt-in and opt-out lists, translates evaluatePreconfiguredExpr to native evaluatePreconfiguredWaf dictionary parameters, remaps signature IDs to v042200, drops retired signature IDs, and u"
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
  upstream_path: skills/cloud/cloud-armor-crs-rule-upgrader/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Cloud Armor OWASP Rule Upgrader (CRS 3.0/3.3 -> 4.22)

This skill guides Network Security Agents and Google Cloud practitioners through
auditing, assessing, and upgrading Google Cloud Armor security policies from
legacy OWASP Core Rule Set (CRS) 3.0 or 3.3 to OWASP CRS 4.22.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

--------------------------------------------------------------------------------

## Prerequisites and Environment Setup

Before auditing or modifying Google Cloud Armor security policies, ensure the
following prerequisites are met:

1.  **Google Cloud SDK**: Install or update the
    [Google Cloud CLI (`gcloud`)](https://docs.cloud.google.com/sdk/docs/install-sdk).
2.  **Project Selection and Active Billing**: Select your target Google Cloud
    project and verify that an active billing account is attached:

    ```bash
    gcloud config set project PROJECT_ID
    gcloud billing projects describe PROJECT_ID --format="value(billingEnabled)"
    ```

3.  **API Enablement**: Enable the Compute Engine API (for Cloud Armor security

    ```bash
    gcloud services enable compute.googleapis.com logging.googleapis.com
    ```

4.  **Authentication**:
    -   **Interactive CLI**: `gcloud auth login`
    -   **Application Default Credentials (ADC)**: `gcloud auth
        application-default login`
    -   **Service Accounts**: Set
        `GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account-key.json"`.
5.  **Required IAM Roles**:
    -   `roles/compute.securityAdmin`: Required to create, update, delete, or
        import Cloud Armor security policies and rules (use
        `roles/compute.securityViewer` for read-only policy audits).
    -   `roles/logging.viewer`: Required to inspect HTTP load balancer preview
6.  **Scope and Regional Availability**:
    -   Cloud Armor security policies can be **Global** (default for global
        external Application Load Balancers) or **Regional** (for regional
        external Application Load Balancers, for example,
        `--region=us-central1`; set a default region via `gcloud config set
        compute/region us-central1`).
        See [Google Cloud Locations](https://cloud.google.com/about/locations)
        for regional availability.
7.  **Pricing and Resource Cleanup**:
    -   Cloud Armor incurs charges per security policy, per rule, and per
        million requests depending on your tier (Standard vs. Enterprise); check
        [Google Cloud Armor Pricing](https://cloud.google.com/armor/pricing)
        for current rates.
    -   **Teardown / Cleanup**: Always delete temporary `--preview` rules
        (`gcloud compute security-policies rules delete PREVIEW_PRIORITY
        --security-policy="POLICY_NAME"`) or standalone test policies (`gcloud
        compute security-policies delete TEST_POLICY_NAME`) after cutover to
        avoid leaving orphan rules that consume policy quota or incur recurring
        rule charges. Before deleting a standalone or legacy security policy,
        first detach it from all backend services (by assigning the replacement
        policy or `--security-policy=""`), otherwise the Cloud Armor API
        rejects the deletion with HTTP 400.

--------------------------------------------------------------------------------

## Quick Start and CLI Helper

For automated, deterministic parsing, signature remapping, and preview-mode
priority allocation, invoke the bundled standalone Python CLI:

```bash
# In-Place Upgrade (Report Summary)

# In-Place Upgrade (Output gcloud commands)

# Preview Mode Upgrade (Generates preview rules at priority - 5)

# Direct stdin piping from gcloud describe
gcloud compute security-policies describe POLICY_NAME --format=json | \
```

See [gcloud_recipes.md](references/gcloud_recipes.md) for full command
workflows.

## Core Upgrade Workflow for Network Security Agent

> [!IMPORTANT] **Mandatory Agent Response Behaviors**: 1. **Explain Both Upgrade
> Modes**: Whenever discussing an upgrade (even if the user asks specifically
> about Preview Mode or In-Place), ALWAYS explain BOTH **In-Place Upgrade**
> (direct in-situ rule replacement, immediate enforcement, zero extra quota) and
> **Preview Mode** (preview rules deployed at lower numeric priority numbers
> inspection in Cloud Logging before cutover). 2. **Handling Policy Audit
> Inquiries**: When asked to audit or inspect a policy (such as
> `'ecommerce-waf'`), if policy JSON is not provided or `gcloud describe` cannot
> reach Google Cloud resources, immediately provide the `gcloud compute
> security-policies describe POLICY_NAME --format=json` command and guide the
> user through the audit checks: - Check for legacy OWASP 3.0 / 3.3 rulesets
> (`sqli-stable`, `xss-stable`, `rce-stable`, `methodenforcement-stable`, or
> `evaluatePreconfiguredExpr`). - Report in-scope WAF rules versus pass-through
> custom rules (such as IP allowlists `SRC_IPS_V1`, rate limiting, or default
> rules `priority: 2147483647`). - Highlight signature count expansions under
> CRS 4.22 (for example, RCE expanding from 11/15 to 44 signatures; SQLi
> expanding to 60 signatures).

When interacting with a customer to upgrade a Cloud Armor security policy,
execute this 5-step workflow:

1.  **Discover and Fetch**: Identify the target security policy and fetch its
    JSON definition.
2.  **Audit and Classify Risk**: Inspect rules, signature count expansions, and
    operational risk levels.
3.  **Confirm Mode and Method Risk**: Align with the customer on Preview Mode
    versus In-Place Upgrade, method enforcement risk, and quota or priority
    constraints.
4.  **Transform Rules**: Translate ruleset names, CEL expressions, signature
    IDs, and `preconfiguredWafConfig` exclusions to CRS 4.22.
    in Cloud Logging.

### Step 1: Policy Discovery and Ingestion

1.  Identify the target security policy name and Google Cloud project.
2.  Fetch the current policy definition via `gcloud`:

    ```bash
    gcloud compute security-policies describe POLICY_NAME --project=PROJECT_ID --format="json"
    ```

    *If policy JSON is not provided or executing in conversational mode, provide
    the `gcloud describe` command and outline the audit criteria below.*

3.  Inspect the `rules` list:

    -   Identify in-scope WAF rules: calls to `evaluatePreconfiguredWaf` or
        `evaluatePreconfiguredExpr` using legacy 3.0 / 3.3 rulesets
        (`sqli-stable`, `xss-stable`, `rce-stable`, `methodenforcement-stable`,
        etc.).
    -   Identify out-of-scope rules: pass-through custom rules (such as pure IP
        allowlists `SRC_IPS_V1`, rate limiting, header matches without WAF
        calls, or default rules `priority: 2147483647`). Pass these through
        unchanged.
    -   Highlight signature coverage expansions (for example, RCE expanding from
        11/15 to 44 signatures; SQLi expanding to 60 signatures in CRS 4.22).

### Step 2: Audit and Risk Classification

Evaluate each in-scope rule against standard operational risk categories:

<!-- mdformat off -->

| Risk Level | Impact Category | Criteria and Recommended Action |
| :--- | :--- | :--- |

> 其余上游内容见 references/overflow.md。
