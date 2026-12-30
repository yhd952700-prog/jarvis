---
name: mem-build
description: "Fully automate a coding task with make-plan, do, and babysit."
version: 1.0.0
author: claude-mem contributors
license: Apache-2.0
source_tier: third_party
category: memory
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "thedotmack/claude-mem"
  upstream_commit: 49cca10182ae44e64a6064c76c9c81d0634b055c
  upstream_path: plugin/skills/build/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected; destructive/account/external actions Hughes-approved.

# Build

Deploy a subagent to fully automate a coding session as if it were typing in it itself.

Use these claude-mem skills in order:

1. `make-plan`
2. `do`
3. `babysit`

Pass the task on word for word, with what the user has already said about it:

Task: $ARGUMENTS
