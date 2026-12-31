---
name: surgical-patch
description: "Fix bugs and small behavior changes at the narrowest responsible layer. Use when regression proof, preserved surrounding behavior, and task-relevant tests matter."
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
  upstream_path: skills/surgical-patch/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Docs only; scripts/hooks/telemetry not extracted; proof and scope discipline unchanged.

# Surgical patch

Reproduce failure first when economical; otherwise capture strongest available evidence.

- Trace symptom to responsible mechanism.
- Change narrowest layer that owns incorrect behavior.
- Preserve unrelated behavior and user changes.
- Avoid cleanup, renaming, and abstraction outside fix.
- Add only regression proof relevant to task.

Run focused proof plus nearest affected gate. Stop when failure is fixed and regression proof passes.
