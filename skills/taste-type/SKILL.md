---
name: taste-type
description: "Use for type directions in Taste Skill and pages led by lettering."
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
  upstream_path: skills/taste-skill/subskills/type/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** New creative surfaces only; Hughes定版 shape and mascot family as-is, never replaced; publishing Hughes-approved.

# Typography as structure

Compare a sentence at three sizes. Try placing the example where line one ends.

For a new logotype run `node "<skill>/scripts/sign.mjs" "Name"`. Match one letter to the subject. Check `proof.html` wide and narrow. Keep the text in `sign.html` with `sign.css`. Preserve supplied marks.

For short names try `--display stacked` with `--title` or a break in `--words`. Check `proof.html`. Keep both fitted lines in `opening.css`.

Fit Latin type around a cutout with `node "<skill>/scripts/poster.mjs" "Title" --image object.webp --alt "description"`. See `use.txt`.

If a material defines the name, try `node "<skill>/scripts/cast.mjs" "Name" --material wool`. Chrome, lacquer and glass also take `--motion`. Keep the HTML text. Skip accent fonts.

At 320px and high zoom test translations, prices, accents and menu labels. Remove indents before shrinking type.
