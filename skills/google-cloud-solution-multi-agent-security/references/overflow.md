    certificates, configure `tlsConfig.trustConfig` referencing a Certificate
    Manager `TrustConfig` on an `AgentConnectivityTemplate`
    (`agent_connectivity_template`) rather than inline `networkConfig`.

--------------------------------------------------------------------------------

## 8. Governance Controls: Model Armor & SGP (`governance_controls_model_armor_sgp`)

*   Use [assets/model-armor-config.yaml](assets/model-armor-config.yaml),
    [assets/sgp-policy.yaml](assets/sgp-policy.yaml), and
    [scripts/enforce_sgp_patch.sh](scripts/enforce_sgp_patch.sh)
    (`?updateMask=metadata`). Because `?updateMask=metadata` replaces the entire
    `metadata` map, fetch and preserve any other `metadata` keys (such as
    `sgpUserIntentMatching`) instead of blindly overwriting with `{}`.

--------------------------------------------------------------------------------

## 9. Multi-Agent Cloud Run Egress (`multi_agent_cloud_run_egress_routing`)

Deliver all components directly:
1.  **Egress Gateway**:
    [assets/agw-egress-config-run.yaml](assets/agw-egress-config-run.yaml)
    (`AGENT_TO_ANYWHERE`, trailing-dot `run.app.` DNS peering).
2.  **Agent Registry**:
    [scripts/register_cloud_run_services.sh](scripts/register_cloud_run_services.sh)
    (`gcloud agent-registry services create`).
3.  **IAP Policy**:
    [assets/iap-policy-multi-agent.json](assets/iap-policy-multi-agent.json).
4.  **Agent Runtime SDK**:
    [scripts/multi_agent_cloud_run.py](scripts/multi_agent_cloud_run.py)
    (`agentplatform.Client`, `client.runtimes.create`, `frameworks.AdkApp`,
    `google-cloud-agentplatform[adk]`, `google-adk[a2a,mcp]`).

--------------------------------------------------------------------------------

## 10. Advanced Model Armor Filtering (`advanced_model_armor_filtering`)

Use `filterRuleSettings` or `sdpSettings.advancedConfig` custom inspect
templates in [assets/model-armor-advanced.yaml](assets/model-armor-advanced.yaml).

--------------------------------------------------------------------------------

## 11. Known Traps & Gotchas (`known_traps_and_gotchas`)

*   **`network_attachment` is `ForceNew`**: Modifying network attachments after
    initial Terraform apply forces gateway recreation.
*   **Authz Policy Limits**: **Egress (`AGENT_TO_ANYWHERE`)** gateways allow at
    most **4 custom authorization policies** concurrently; **Ingress
    (`CLIENT_TO_AGENT`)** gateways support at most **1 `CONTENT_AUTHZ`** policy
    and do not support IAP `REQUEST_AUTHZ` extensions.
