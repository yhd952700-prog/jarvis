---
name: taste-signal
description: "Use with signal directions in Taste Skill for software marketing, sound and data examples."
version: 1.0.0
author: Leonxlnx
license: MIT
source_tier: third_party
category: design
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "Leonxlnx/taste-skill"
  upstream_commit: 033b4aa63209158a6a8dd90c8a20bc2e782efbca
  upstream_path: skills/taste-skill/subskills/signal/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative surfaces only; Hughes定版 shape and mascot family as-is, never replaced; publishing Hughes-approved.

# Software, sound and data

Show one result. Label samples. Keep timeline, controls and notes in the demo.

Sync picture and playhead. Wait for input before sound. Offer pause, reset and a still result. Test gaps, long names, invalid input and keys.

To show rhythm or changing light use `--light` with `--start --type --words labels.json` and no media flags. Give 2–6 hex colors, paper first. `spectrum` fills the background. `instrument` spreads out a sequence. `track` follows a detail in close-up. Keep WebPs and defer `light.js`. For `viewport` and `instrument`, see `data-ts-landing` in opening.html. Show the task below.

For a separate background run `node "<skill>/scripts/gradient.mjs" <hex,hex,hex> --shape prism --at mid-left`. Check both crops and contrast.
