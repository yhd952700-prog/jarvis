---
name: taste-character
description: "Use with character directions in Taste Skill for original figures that teach an interaction or react to state."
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
  upstream_path: skills/taste-skill/subskills/character/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative surfaces only; Hughes定版 shape and mascot family as-is, never replaced; publishing Hughes-approved.

# Character and illustration

Give the figure one verb from the task. Hide it. Can the control and label still explain what changed?

Sketch rest, contact and arrival in silhouette at actual size. Plant the foot or hinge. Eyes lead, loose parts follow. Settle once. Skip idle bouncing.

Run `node "<skill>/scripts/mascot.mjs"` to browse actions. Draw once with `--from id,id` using suitable IDs. Edit poses, color and timing in `index.html`. Use `--drawing art.json` for original paths. See [drawing and Rive export](drawing.md). For a title against a figure try `node "<skill>/scripts/poster.mjs" "your title" --drawing art.json`.

Bind motion to a real state change. Interrupt from the current pose. Undo returns the prop. Show failure separately. On phones check all poses for overlap with text, focus and controls. Skip travel outside the view. Reduced motion shows the result directly.
