---
name: taste-print
description: "Use with print directions in Taste Skill for posters, publications and invitations."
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
  upstream_path: skills/taste-skill/subskills/print/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative surfaces only; Hughes定版 shape and mascot family as-is, never replaced; publishing Hughes-approved.

# Print

What opens up? A program can show the date outside and sessions inside. Keep real proportions and room at the binding. Omit fake marks, issue numbers and extra grain.

Around cutouts, fit live type with [poster.mjs](../../scripts/poster.mjs) and `--image`. Keep the license.

For two inks try [ink.mjs](../../scripts/ink.mjs) with `--image` or two `--plate` files. In `register` put ink.html alone in .work and link ink.css. Move only the ink. Keep words clear.

For facing pages or a concertina use `foldout`, [paper.css](../../assets/paper/paper.css) and [paper.js](../../assets/paper/paper.js). Match proportions. Set `--ts-paper-stock` and `--ts-page-min` (pixels). On phones move copy below. Let readers open the full work.
