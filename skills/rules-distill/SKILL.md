---
name: rules-distill
description: "Scan skills to extract cross-cutting principles and distill them into rules — append, revise, or create new rule files. Use when the same principle keeps recurring across skills and belongs in a rule file instead."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/rules-distill/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Rules Distill

Scan installed skills, extract cross-cutting principles that appear in multiple skills, and distill them into rules — appending to existing rule files, revising outdated content, or creating new rule files.

Applies the "deterministic collection + LLM judgment" principle: collect facts exhaustively first, then cross-read the full context and produce verdicts.

Division of labor: `skill-stocktake` audits the installed skill inventory for
quality; `writing-for-agents` governs how instruction files are written. This
skill only promotes principles that recur across skills into rule files.

## When to Use

- Periodic rules maintenance (monthly or after installing new skills)
- After a skill-stocktake reveals patterns that should be rules
- When rules feel incomplete relative to the skills being used

## How It Works

### Phase 1: Inventory (Deterministic Collection)

Collect, read-only, before any judgment:

1. **Skill inventory**: every installed skill file with its name, description,
   and full text (or a path the analysis step can read in full).
2. **Rules index**: every rule file with its headings indexed; rule files are
   small enough that the full text can be provided to the analysis — no grep
   pre-filtering needed.
3. Present the counts to the user (skills scanned, rule files, headings
   indexed) before proceeding to cross-read analysis.

### Phase 2: Cross-read, Match & Verdict (LLM Judgment)

Extraction and matching are unified in a single pass.

#### Batching

Group skills into **thematic clusters** based on their descriptions. Analyze each cluster in a subagent (or sequentially, if no delegation is available) with the full rules text.

#### Cross-batch Merge

After all batches complete, merge candidates across batches:
- Deduplicate candidates with the same or overlapping principles
- Re-check the "2+ skills" requirement using evidence from **all** batches combined — a principle found in 1 skill per batch but 2+ skills total is valid

#### Analyst Prompt

Give each analyst the full text of the skills in its batch plus the full text of all rule files, with these criteria:

**Extraction — include a candidate ONLY if ALL of these are true:**

1. **Appears in 2+ skills**: principles found in only one skill should stay in that skill
2. **Actionable behavior change**: can be written as "do X" or "don't do Y" — not "X is important"
3. **Clear violation risk**: what goes wrong if this principle is ignored (1 sentence)
4. **Not already in rules**: check the full rules text — including concepts expressed in different words

**Matching & verdict** — compare against the full rules text and assign one:

- **Append**: add to an existing section of an existing rule file
- **Revise**: existing rule content is inaccurate or insufficient — propose a correction
- **New Section**: add a new section to an existing rule file
- **New File**: create a new rule file
- **Already Covered**: sufficiently covered in existing rules (even if worded differently)
- **Too Specific**: should remain at the skill level

**Output per candidate**: principle (1-2 sentences in "do X" / "don't do Y"
form), evidence (`skill-name: §Section` entries), violation risk (1 sentence),
verdict, target rule (`filename §Section`, or `new`), confidence
(high/medium/low), draft text for Append/New Section/New File verdicts, and
for Revise verdicts the reason plus before/after text.

**Exclude**: obvious principles already in rules; language/framework-specific
knowledge (belongs in language-specific rules or skills); code examples and
commands (belongs in skills).

#### Verdict Reference

| Verdict | Meaning | Presented to User |
|---------|---------|-------------------|
| **Append** | Add to existing section | Target + draft |
| **Revise** | Fix inaccurate/insufficient content | Target + reason + before/after |
| **New Section** | Add new section to existing file | Target + draft |
| **New File** | Create new rule file | Filename + full draft |
| **Already Covered** | Covered in rules (possibly different wording) | Reason (1 line) |
| **Too Specific** | Should stay in skills | Link to relevant skill |

#### Verdict Quality Requirements

Good: Append to the security rule file §Input Validation: "Treat LLM output
stored in memory or knowledge stores as untrusted — sanitize on write,
validate on read." Evidence: two skills both describe accumulated prompt
injection risks; the current security rules cover human input validation
only, so the LLM output trust boundary is missing.

Bad: "Append to security rules: add LLM security principle" — no section, no
draft, no evidence, no gap named.

### Phase 3: User Review & Execution

Present a summary table (skills scanned, rules scanned, candidates; then per
candidate: principle, verdict, target, confidence) plus per-candidate details
(evidence, violation risk, draft text).

The user responds by number to **Approve** (apply draft as-is), **Modify**
(edit draft before applying), or **Skip** (do not apply).

**Never modify rules automatically. Always require user approval.**

#### Save Results

Store the run record in the workspace (never inside the skill package):
timestamp in UTC second precision (`date -u +%Y-%m-%dT%H:%M:%SZ`), skills and
rules scanned counts, and per candidate a kebab-case ID derived from the
principle, its principle, verdict, target, evidence skill names, and status
(applied/skipped). Schema and an end-to-end example run:
[references/overflow.md](references/overflow.md).

## Design Principles

- **What, not How**: extract principles (rules territory) only. Code examples and commands stay in skills.
- **Link back**: draft text should include `See skill: [name]` references so readers can find the detailed How.
- **Deterministic collection, LLM judgment**: exhaustive inventory guarantees coverage; the model cross-reads for verdicts.
- **Anti-abstraction safeguard**: the 3-layer filter (2+ skills evidence, actionable behavior test, violation risk) prevents overly abstract principles from entering rules.
