---
name: research
description: "Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent."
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
  upstream_path: skills/engineering/research/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window. If no background agent is available, do the same work inline in a separate pass and say so.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it.
2. Write the findings to a single Markdown file, citing each claim's source.
3. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.
