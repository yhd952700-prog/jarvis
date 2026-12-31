---
name: handoff
description: "Compact the current conversation into a handoff document for another agent to pick up. Use only when the user explicitly asks for a handoff, optionally naming what the next session will be used for."
version: 1.0.0
author: Matt Pocock
license: MIT
source_tier: third_party
category: general
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "mattpocock/skills"
  upstream_commit: 6634aff3416b6cd9cc6ac825ab68349096ff35eb
  upstream_path: skills/productivity/handoff/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

Invoke only when the user explicitly asks for a handoff. Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save to the temporary directory of the user's OS (`$TMPDIR`, else `/tmp`; `%TEMP%` on Windows) - not the current workspace.

Start the document with the date and time you wrote it, and tell the next agent that every claim was true then but may have moved on: check any state (branches, PRs, issues) before acting on it.

Include a "suggested skills" section in the document, naming which skills the next agent should invoke.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
