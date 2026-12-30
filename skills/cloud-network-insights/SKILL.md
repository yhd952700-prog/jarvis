---
name: cloud-network-insights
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
  upstream_path: skills/cloud/cloud-network-insights/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Cloud Network Insights

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Task Router

Cloud Network Insights runs synthetic network and web tests from Monitoring
Points (MPs) that report to Broadcom AppNeta. Find the user's task, run its
check-first command, and follow only the linked steps.

| Task | Check first | Steps |
| :--- | :--- | :--- |
| Enable Cloud Network Insights or check its status | `providers list` | [1. Enable](#1-enable-cloud-network-insights) |
| Deploy a container (c50) MP or the Compute Engine appliance | `monitoring-points list` | [2. Deploy](#2-deploy-monitoring-points) |
| Deploy an MP on AWS or Azure (CloudFormation, Bicep, or Terraform) | `monitoring-points list` | [2. Deploy](#2-deploy-monitoring-points) |
| Deploy an MP on Kubernetes, VMware, or KVM | `monitoring-points list` | [Platform Summary](references/monitoring-point-deployment.md#2-platform-summary) |
| Bring back (recreate) an `OFFLINE` MP whose VM or host is gone or broken | `monitoring-points list` | [Recreate](references/monitoring-point-deployment.md#8-recreate-an-offline-monitoring-point) |
| Create Network or Web monitoring policies | AppNeta reachability probe | [3. Policies](#3-monitoring-policies-and-alarm-rules) |
| Verify Monitoring Points and paths | `monitoring-points list` | [4. Verify](#4-verify-monitoring-points-and-paths) |
| Remove specific policies or Monitoring Points, or everything you set up | `monitoring-points list`; list and confirm first (Rule 4) | [5. Clean Up](#5-clean-up) |
| Turn Cloud Network Insights off | `providers list`; warn and ask first (Rule 4) | [Turning Off](#turning-cloud-network-insights-off) |
| Alert policies, alarm logs, and path metrics | `gcloud monitoring policies list` | [6. Alerts](#6-alert-policies-cloud-logging-and-cloud-monitoring-metrics) |
| Troubleshoot a Monitoring Point | `monitoring-points describe` | [7. Troubleshoot](#7-troubleshoot-monitoring-points) |

Check-first commands (`PROVIDER_ID` is `external` when Cloud Network Insights
was enabled in the Google Cloud console):

```bash
gcloud network-management network-monitoring-providers list --location=global \
  --project=PROJECT_ID --format="table(name.basename(),state,providerUri)"
gcloud network-management network-monitoring-providers monitoring-points list \
  --network-monitoring-provider=PROVIDER_ID --location=global --project=PROJECT_ID \
  --format="table(name.basename(),displayName,type,connectionStatus)"
```

## Rules

> 其余上游内容见 references/overflow.md。
