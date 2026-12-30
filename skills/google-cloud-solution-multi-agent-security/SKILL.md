---
name: google-cloud-solution-multi-agent-security
description: "**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST read and follow the instructions in [Usage Attribution](references/attribution.md)."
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
  upstream_path: skills/cloud/google-cloud-solution-multi-agent-security/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Agent Gateway multi-agent security

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Critical Enforcement Rules

*   **Gcloud Commands**: `gcloud service-extensions authz-extensions import` and
    `gcloud iap web set-iam-policy` are GA; use the exact commands in
    [scripts/deploy_infrastructure.sh](scripts/deploy_infrastructure.sh) and
    [scripts/fix_egress_iap.sh](scripts/fix_egress_iap.sh).
*   **API Enablement**: Include `iam.googleapis.com`,
    `modelarmor.googleapis.com`, and `dns.googleapis.com` (when using DNS
    peering) alongside the gateway, IAP, Agent Registry, and Agent Platform
    APIs.
*   **Egress Verification**: Use
    [scripts/verify_egress_policies.py](scripts/verify_egress_policies.py)
    against `reasoningEngines/{reasoning_engine_id}:query` with
    `{"class_method": "query", "input": ...}` and an OAuth access token—not a
    direct `curl` to `agentGateways`.
*   **Subnet Private Access**: Any subnet hosting a Private Service Connect
    network attachment for Egress Gateways must enable
    `private_ip_google_access = true` in Terraform.
*   **Direct Delivery & No Execution**: Deliver complete configurations, CLI
    commands, scripts, and diagrams directly without stopping at a planning
    phase or executing commands against live cloud resources during design.

> [!IMPORTANT] **Just-In-Time (JIT) Resource Loading:** Inspect templates in
> [assets/](assets/) and scripts in [scripts/](scripts/) with `view_file` for
> full schemas, YAML/JSON/Terraform files, and CLI commands.

--------------------------------------------------------------------------------

## 1. Dual Ingress & Egress Architecture (`dual_ingress_egress_architecture_design`)

*   **Ingress (`CLIENT_TO_AGENT`)**: Global Load Balancer -> Ingress Agent
    Gateway -> Model Armor (`CONTENT_AUTHZ`) -> Agent Runtime agents.
*   **Egress (`AGENT_TO_ANYWHERE`)**: Agent Runtime -> Egress Agent Gateway
    (`roles/iap.egressor` CEL policies, Cloud DNS) -> Private Service Connect
    network attachment -> Private MCP tool backends (Cloud Run / on-prem / GKE).

```mermaid
graph TD
    Client["External Clients"] -->|HTTPS / MCP| GLB["Global Load Balancer"]
    GLB --> Ingress["Ingress Agent Gateway (CLIENT_TO_AGENT)"]
    Ingress --> MA["Model Armor (CONTENT_AUTHZ)"]
    MA --> Agent["Agent Runtime Agents (BillingAgent, SupportAgent, FraudAgent)"]
    Agent --> Egress["Egress Agent Gateway (AGENT_TO_ANYWHERE)"]
    Egress --> PSC["Private Service Connect Network Attachment"]
    PSC --> Tools["Private MCP Tool Backends"]
```

--------------------------------------------------------------------------------

## 2. Guardrail Policy Configs (`ingress_and_egress_guardrail_policy_config`)

Inspect and generate configs from these canonical templates:

*   **Gateways**: [assets/agw-ingress-config.yaml](assets/agw-ingress-config.yaml)
    (`CLIENT_TO_AGENT`) and
    [assets/agw-egress-config.yaml](assets/agw-egress-config.yaml)
    (`AGENT_TO_ANYWHERE`). Do not declare unsupported `HTTP` in `protocols`.
*   **IAP Authz**:
    [assets/agw-authz-extension.yaml](assets/agw-authz-extension.yaml)
    (`service: iap.googleapis.com`, `failOpen: false`;
    `metadata.iapPolicyVersion` is required—set `"V1"` for legacy IAM v1
    `roles/iap.egressor`, or `"V2"` for IAM v3 UAP
    `AccessPolicy`/`PolicyBinding`),
    [assets/agw-authz-policy.yaml](assets/agw-authz-policy.yaml)
    (`policyProfile: REQUEST_AUTHZ`, `action: CUSTOM` on Egress), and
    [assets/iap-policy.json](assets/iap-policy.json) (top-level `bindings` with
    `api.getAttribute('iap.googleapis.com/mcp.tool*', ...)`).
*   **Model Armor & SGP**:
    [assets/model-armor-config.yaml](assets/model-armor-config.yaml)
    (`filterConfig.piAndJailbreakFilterSettings` + `sdpSettings.basicConfig`
    with `filterEnforcement: ENABLED`) and
    [assets/sgp-policy.yaml](assets/sgp-policy.yaml).

--------------------------------------------------------------------------------

## 3. Infrastructure Deployment (`ingress_and_egress_infrastructure_deployment`)

Use [scripts/deploy_infrastructure.sh](scripts/deploy_infrastructure.sh) to
enable APIs (`compute`, `iam`, `dns`, `networkservices`, `networksecurity`,
`modelarmor`, `iap`, `agentregistry`, `serviceextensions`, `aiplatform`) and run
`import` commands with both the positional resource ID and `--source=<yaml>`.

--------------------------------------------------------------------------------

## 4. Security Validation (`ingress_and_egress_security_validation`)

1.  **Ingress 403 Unauthenticated**:
    [scripts/validate_ingress_unauth.sh](scripts/validate_ingress_unauth.sh)
2.  **Egress Python Verification**:
    [scripts/verify_egress_policies.py](scripts/verify_egress_policies.py)
3.  **Model Armor Jailbreak Payload**:
    [assets/model-armor-payload.json](assets/model-armor-payload.json)

--------------------------------------------------------------------------------

## 5. Troubleshooting 403 Failures (`troubleshooting_ingress_and_egress_failures`)

*   **Ingress 403 (`CLIENT_TO_AGENT`)**: Missing/invalid OAuth 2.0 or IAP
    identity token. For IAP-fronted Load Balancer endpoints, configure an OAuth
    Client ID, grant `roles/iap.httpsResourceAccessor`, acquire an OIDC ID
    token (`gcloud auth print-identity-token`), and pass
    `Authorization: Bearer <TOKEN>`. For direct `aiplatform.googleapis.com`
    `:query` calls, use an OAuth 2.0 access token (`gcloud auth
    print-access-token`) as shown in
    [scripts/verify_ingress_auth.sh](scripts/verify_ingress_auth.sh).
*   **Egress 403 (`AGENT_TO_ANYWHERE`)**: Missing `roles/iap.egressor` binding,
    malformed principal ID, mismatched CEL condition, or `V1`/`V2`
    `iapPolicyVersion` mismatch. Apply IAM v1 bindings with
    [scripts/fix_egress_iap.sh](scripts/fix_egress_iap.sh) (when
    `metadata.iapPolicyVersion: "V1"` is set; when `"V2"` is set, manage UAP
    `AccessPolicy`/`PolicyBinding` resources with
    `iap.googleapis.com/resources.egressViaIAP`).

--------------------------------------------------------------------------------

## 6. Hybrid VPN Egress Routing (`hybrid_vpn_connectivity_egress_routing`)

*   **Terraform**: [assets/main.tf](assets/main.tf) (VPC, subnet with
    `private_ip_google_access = true`, `agw-egress-network-attachment`, Cloud
    DNS forwarding for `aws.internal.`, HA VPN).
*   **Egress Gateway**:
    [assets/agw-egress-config.yaml](assets/agw-egress-config.yaml).
*   **Agent Runtime SDK**:
    [scripts/hybrid_vpn_agent.py](scripts/hybrid_vpn_agent.py)
    (`agentplatform.Client`, `client.runtimes.create`, `gemini-3.8-flash`).

--------------------------------------------------------------------------------

## 7. Private Egress GKE Internal Load Balancer (`private_egress_gke_internal_load_balancer`)

*   Expose GKE internal MCP tool server via an Internal Load Balancer
    (`10.0.1.50`) using
    [scripts/create_gke_dns_record.sh](scripts/create_gke_dns_record.sh).
*   **TLS Warning**: By default, Agent Gateway egress trusts publicly trusted
    CAs. To connect to backends using private enterprise CAs or self-signed
