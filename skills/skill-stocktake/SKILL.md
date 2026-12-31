---
name: skill-stocktake
description: "Audit the installed skill inventory for quality. Supports Quick Scan (changed skills only) and Full Stocktake modes with sequential batch evaluation. Use for periodic inventory review: keep, improve, update, retire, or merge decisions across all installed skills."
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
  upstream_path: skills/skill-stocktake/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# skill-stocktake

Audit all installed skills using a quality checklist + holistic judgment.
Two modes: Quick Scan for recently changed skills, Full Stocktake for a
complete review.

Division of labor: `skill-scout` searches for existing skills before creating
one; `skill-security-audit` vets a skill before installation; `skill-creator`
authors and iterates a single skill. This skill periodically re-judges the
whole installed inventory. It never deletes or archives anything itself —
archive/delete always requires explicit user confirmation.

## Scope

Targets are the skill roots the user names, by default the Jarvis `skills/`
tree plus any project-level skill directory the user points at. **At the
start of Phase 1, explicitly list which roots were found and scanned.**
Archived/trash directories are excluded from both modes. If an older results
record contains archived entries, start a new Full Stocktake before resuming
Quick Scan — an ordinary save merges and does not remove archived records.

## Modes

| Mode | Trigger | Duration |
|------|---------|---------|
| Quick Scan | results record exists (default) | 5–10 min |
| Full Stocktake | results record absent, or user asks for full | 20–30 min |

The results record lives in the workspace (never inside the skill package)
and carries mode, batch progress, and per-skill verdicts keyed by path.
Schema: [references/overflow.md](references/overflow.md).

## Quick Scan Flow

Re-evaluate only skills that have changed since the last run:

1. Read the results record.
2. Diff the live inventory against it by path + modification time.
3. If nothing changed: report "No changes since last run." and stop.
4. Re-evaluate only changed files using the Phase 2 criteria.
5. Carry forward unchanged skills from previous results.
6. Output only the diff, then merge-save the updated record.

## Full Stocktake Flow

### Phase 1 — Inventory

Enumerate skill files read-only: path, frontmatter (name, description), and
UTC modification time for each. Present the scan summary (roots found/not
found with file counts) and an inventory table (skill, usage if measured,
description).

Usage counts come only from a real usage log if one exists. When no usage
data exists, mark usage **unmeasured** in inventory and summary tables — a
numeric `0` means a log exists but recorded no use in that window. Missing
usage data is never evidence for retiring a skill.

**Cache/resume semantics.** A new full run starts with an empty evaluation
and `batch_progress {total, evaluated: 0, status: "in_progress"}`. A resumed
run keeps a saved evaluation only when its path is still live and its saved,
non-null mtime matches the fresh inventory; changed skills and entries
without an mtime require re-evaluation. A full-snapshot replace removes
archived/deleted entries and refreshes progress counts even when no new batch
remains; never use the empty initialization payload for a resume. Later
chunks, completion updates, and Quick Scans merge into the current run
instead of replacing it, so earlier results are not lost.

**Resume detection:** if the record says `in_progress`, reconcile it against
the fresh inventory first, then evaluate only paths absent from the
reconciled map. If none remain, persist completion immediately.

### Phase 2 — Quality Evaluation

Evaluate in batches of ~20 skills to keep context manageable, delegating each
batch when delegation is available and running sequentially otherwise. Copy
the actual inventory values into the batch brief; shell variables do not
carry over into delegated calls. Include the full inventory for overlap
checks and explicitly identify the paths in the current batch. Do not send
literal inventory or checklist placeholders.

Each batch returns a `skills` map keyed by inventory path; every entry
carries its `path`, scanned `mtime`, `verdict`, and a self-contained
`reason`. Use the same path keys across all batches so merging cannot
overwrite a different skill with the same name. After each chunk, merge-save
with cumulative `evaluated` = distinct evaluated paths including saved
batches. Persist completion (`status: "completed"`, evaluated = total)
before Phase 3; if evaluated ≠ total, the run is not complete — say so.

Each skill is evaluated against this checklist:

- [ ] Content overlap with other skills checked
- [ ] Overlap with memory / standing instruction files checked
- [ ] Freshness of technical references verified (check current docs if tool names / CLI flags / APIs are present)
- [ ] Usage frequency considered when measured; missing observations marked unmeasured, not treated as zero

Verdict criteria:

| Verdict | Meaning |
|---------|---------|
| Keep | Useful and current |
| Improve | Worth keeping, but specific improvements needed |
| Update | Referenced technology is outdated (verify against current docs) |
| Retire | Low quality, stale, or cost-asymmetric |
| Merge into [X] | Substantial overlap with another skill; name the merge target |

Evaluation is **holistic judgment** — not a numeric rubric. Guiding dimensions:
- **Actionability**: code examples, commands, or steps that let you act immediately
- **Scope fit**: name, trigger, and content are aligned; not too broad or narrow
- **Uniqueness**: value not replaceable by memory, standing instructions, or another skill
- **Currency**: technical references work in the current environment

**Reason quality** — `reason` must be self-contained and decision-enabling;
never "unchanged" alone, always restate the core evidence.
- **Retire**: (1) the specific defect, (2) what covers the need instead.
  Bad: "Superseded". Good: "Superseded by continuous-learning-v2, which
  covers all the same patterns plus confidence scoring; nothing unique left."
- **Merge**: name the target and what to integrate. Bad: "Overlaps with X".
  Good: "42-line thin content; Step 4 of chatlog-to-article covers the same
  workflow — integrate the 'article angle' tip as a note there."
- **Improve**: the specific change (section, action, target size). Bad: "Too
  long". Good: "276 lines; 'Framework Comparison' duplicates
  ai-era-architecture-principles; delete it to reach ~150 lines."
- **Keep** after an mtime-only change: restate the original rationale.

### Phase 3 — Summary Table

| Skill | Usage | Verdict | Reason |
|-------|-------|---------|--------|

### Phase 4 — Consolidation

1. **Retire / Merge**: justify per file before confirming with the user —
   the specific problem, what alternative covers the functionality (Merge:
   target + content to integrate), and removal impact (dependents, memory
   references, workflows).
2. **Improve**: specific suggestions with rationale; user decides.
3. **Update**: present updated content with sources checked.
4. Propose compressing standing-instruction files past ~100 lines of
   skill-overlapping content.

## Notes

- Evaluation is blind: the same checklist applies to all skills regardless of origin (third-party extracted, self-authored, auto-extracted). No verdict branching by skill origin.
- Archive / delete operations always require explicit user confirmation.
- `evaluated_at` in the results record is the actual UTC completion time (`date -u +%Y-%m-%dT%H:%M:%SZ`), never a date-only approximation.
