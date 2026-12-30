---
name: verify-and-stop
description: "Prove existing work meets acceptance conditions without expanding scope; validation-only and last-mile proof."
version: 1.0.0
author: Julius Brussee
license: Apache-2.0
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "JuliusBrussee/caveman"
  upstream_commit: 95227c7c981aa64e97c2398cb3d704e2612fe4b7
  upstream_path: skills/verify-and-stop/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Proof only, no scope expansion; pass/fail/unavailable/blocked stated exactly.

# Verify and stop

Translate acceptance conditions into smallest sufficient proof set.

- Reuse still-current results with matching repository state.
- Run focused checks before wider gates.
- Distinguish pass, fail, unavailable, and blocked exactly.
- Do not edit product code unless verification request includes fixes.
- Do not add polish, cleanup, or unrelated tests after criteria pass.

Stop immediately when acceptance proof is complete. Report commands, results, and unresolved risk only.
