---
name: gke-compute-classes
description: "Guidance on configuring, optimizing, and troubleshooting GKE ComputeClasses."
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
  upstream_path: skills/cloud/gke-compute-classes/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---


# GKE ComputeClasses

Guidance on configuring, optimizing, and troubleshooting GKE ComputeClasses.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read [Usage Attribution](references/attribution.md).

## When to use

-   **Cost optimization:** Spot VMs with on-demand fallback.
-   **GPU/TPU workloads:** Target specific accelerators (e.g., L4, H100, v5p).
-   **Performance & Arm64 tuning:** Select specific machine families (`c3`, `c4`, `n4`, or Google Axion Arm64 `n4a`, `c4a`).
-   **Zone targeting:** Colocate workloads with zonal resources.
-   **Sandboxed AI agents & microVMs:** Container sandboxing (gVisor) and hardware-isolated microVMs with nested virtualization (GKE Agent Sandbox, Agent Substrate).

--------------------------------------------------------------------------------

## Critical rules
- **CODE-FIRST VERIFICATION (OPEN-SOURCE CODEBASE):** GKE Cluster Autoscaler and ComputeClasses are open-sourced at `https://github.com/GoogleCloudPlatform/cluster-autoscaler`. When user questions challenge or explore undocumented/subtle behaviors, or when guidance is not explicitly established in this skill, **VERIFY BEHAVIOR DIRECTLY IN CODE**. Default to read-only raw GitHub file fetches or official `.md` GKE documentation links; **require explicit user confirmation before running `git clone` onto the local host**. When inspecting commit history (`git log -S`, `git blame`), communicate the exact commit/version/date range to the user. See `references/compute-class-code-index.md` for exact package and symbol mappings.

## Engagement rules: Generalized first, refine later

ComputeClasses depend on zone availability, CUDs, and workload constraints. **Do
not block the user's initial request.** If asked for YAML/recommendations:

> 其余上游内容见 references/overflow.md。
