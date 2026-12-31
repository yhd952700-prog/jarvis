---
name: integration-connectors-network-troubleshooting
description: "Diagnose and resolve network connectivity, Private Service Connect, load balancer, firewall, and Cloud DNS failures for Google Cloud Integration Connectors across public internet endpoints and private"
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
  upstream_path: skills/cloud/integration-connectors-network-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Integration Connectors Network Troubleshooting

Diagnose and resolve network connectivity, Private Service Connect, load
balancer, firewall, and Cloud DNS failures for Google Cloud Integration
Connectors across public internet endpoints and private backends (Compute Engine
VMs, Google Kubernetes Engine (GKE), On-Premises via Cloud VPN/Interconnect,
Cloud SQL, third-party SaaS Private Service Connect services, and Cloud
Run/Cloud Run functions).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Progressive Disclosure (Context Efficiency)

-   After reading `references/attribution.md`, execute **Step 0**
    (`connections.get?view=FULL`) and either the **Public Branch**
    (`regionalSettings`) or **Step 1** (`endpointAttachments`) **before**
    reading other files in `references/`.
-   Only read `references/architecture-patterns-and-remediation.md` or
    `references/connectivity-tests-and-dns.md` when the confirmed path requires
    those specific remediation commands or DNS/Connectivity Test steps. Do not
    pre-read sibling skills unless handing off.

## Tooling and Scope Boundaries

-   **REST for Integration Connectors; `gcloud` for VPC, DNS, and Cloud SQL.**
    There is no `gcloud connectors` command group. Query Integration Connectors
    resources (`connections`, `endpointAttachments`, `managedZones`,
    `regionalSettings`) via `https://connectors.googleapis.com/v1/...` using
    `curl`, and inspect VPC Service Attachments, Forwarding Rules, Backend
    Services, NEGs, Firewalls, Cloud DNS, Cloud SQL, and Network Management
    Connectivity Tests using `gcloud`.
-   **Tenant Project Architecture (`CONNECTOR_TENANT_PROJECT`):** Integration
    Connectors runs each connection's runtime nodes inside a Google-managed
    tenant project whose ID (typically ending in `-tp`; always copy the exact
    value from `serviceDirectory`) is exposed in the connection's
    `serviceDirectory` field (`connections.get?view=FULL`) and in the Cloud
    console Connection details page. You do **not** have direct IAM access to
    run `gcloud` commands inside that tenant project; its ID is used
    specifically to allowlist consumer projects on your Producer Private Service
    Connect Service Attachment (`consumerAcceptLists`) or Cloud SQL instance
    (`allowedConsumerProjects`).
-   **Sibling skills:**
    -   Use `integration-connectors-troubleshooting` for Secret Manager
        permissions (`roles/secretmanager.viewer` +
        `roles/secretmanager.secretAccessor`), OAuth 2.0
        `AUTHORIZATION_REQUIRED`, caller IAM (`roles/connectors.invoker`),
        schema refresh (`connectionSchemaMetadata`), Eventing
        (`:repairEventing`), HTTP 429 node throttling, and idle node billing.
    -   Use `application-integration-troubleshooting` for workflow execution
        states, suspensions, and task retry policies.

## Safety and Confirmation Rules

-   **Read-only checks run freely:** `connections.get`,
    `endpointAttachments.get`, `managedZones.list`, `regionalSettings.get`,
    `gcloud compute service-attachments describe`, `forwarding-rules list`,
    `backend-services describe`, `network-endpoint-groups list`,
    `firewall-rules list`, `gcloud dns`, `gcloud sql instances describe`, and
    `gcloud logging read`.
-   **State-changing actions require explicit user confirmation.** Before
    modifying host CLI state (`gcloud auth login`, `gcloud config set project` —
    prefer passing `--project="PROJECT_ID"` explicitly), enabling APIs
    (`gcloud services enable`), modifying Private Service Connect Service
    Attachments (`--consumer-accept-list`, `--reconcile-connections`), creating
    or updating VPC firewall rules, patching Cloud SQL SSL modes (`--ssl-mode`)
    or `--allowed-psc-projects`, enabling Static Outbound IPs
    (`regionalSettings`), creating Cloud DNS zones/records, updating/re-applying
    a connection to pick up DNS changes (restarts the connection runtime), or
    creating/deleting Network Management Connectivity Tests (`connectivity-tests
    create` / `connectivity-tests delete`), show the exact command and wait for
    user approval.

## Prerequisites and Setup Check

-   **CLI and evidence-mode fallback:** Requires `curl` and the Google Cloud CLI
    ([install gcloud](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
    If `gcloud` or live project access is unavailable, proceed in evidence mode
    by asking the user for the `connections.get?view=FULL` JSON, Endpoint
    Attachment / Service Attachment YAML, and Connectivity Test trace outputs.
-   **Billing, pricing, and locations:** Ensure the Google Cloud project has an
    active billing account attached (see
    [Google Cloud Pricing](https://cloud.google.com/pricing) and
    [Integration Connectors regional availability](https://docs.cloud.google.com/integration-connectors/docs/locations.md)).
-   **Operator IAM roles (read-only diagnostics):** Ensure the troubleshooting
    identity holds `roles/connectors.viewer`, `roles/compute.networkViewer`,
    `roles/networkmanagement.admin` (or `roles/networkmanagement.viewer` for
    existing tests), `roles/dns.reader`, `roles/cloudsql.viewer`,
    `roles/logging.viewer`, `roles/serviceusage.serviceUsageViewer`, plus
    branch-specific roles: `roles/iam.securityReviewer` (Two-Zone Cloud DNS
    `get-iam-policy`), `roles/run.viewer` (Pattern 4 Cloud Run), and
    `roles/integrations.integrationViewer` (`STATIC_IP` Application Integration
    bypass disambiguation).

```bash
# Confirm active project context and project number (prefer --project over mutating gcloud config;
# ask user before running `gcloud auth login` or `gcloud config set project "PROJECT_ID"`)
gcloud config get-value project
gcloud projects describe "PROJECT_ID" --format="value(projectNumber)"

# Verify required APIs are enabled (enable missing APIs after user confirmation via:
# gcloud services enable connectors.googleapis.com compute.googleapis.com \
#   dns.googleapis.com networkmanagement.googleapis.com sqladmin.googleapis.com \
#   --project="PROJECT_ID")
gcloud services list --enabled --project="PROJECT_ID" \
  --filter="config.name:(connectors.googleapis.com OR compute.googleapis.com OR dns.googleapis.com OR networkmanagement.googleapis.com OR sqladmin.googleapis.com)"
```

## Symptom Correlation and Error Code Matrix

Integration Connectors uses embedded **CData drivers** for database, ERP, and
SaaS connectors, which emit bracketed transport codes (`[10001]`–`[10005]`):

Error Code / String                                                                                       | Layer                             | Definitive Meaning and Primary Root Cause                                                                                                                                                                                                                                                                                                          | Go To
