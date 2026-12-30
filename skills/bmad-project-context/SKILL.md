---
name: bmad-project-context
description: "Set up, adopt, refresh, record pitfalls in, or audit a repository''s AGENTS.md so AI agents follow verified commands, policies, conventions, and repo-native standards. Use when the user says \"set up AGENTS.md\", \"audit AGENTS.md\", \"refresh project context\", \"adopt AGENTS.md\", or \"record an agent mist"
version: 1.0.0
author: BMad Code, LLC
license: MIT
source_tier: third_party
category: planning
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "bmad-code-org/BMAD-METHOD"
  upstream_commit: 2047f07bc848a1f92fa28790237092cf3d260427
  upstream_path: skills/method/bmad-project-context/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/plan/review only; decisions, spend and external sharing Hughes-approved.

# Overview

Start chat replies and progress updates with `{workflow.icon}` once after any speaker icon, then a space. Stop at handoff. Skip empty or disabled icons, artifacts, headless runs and exact outputs.

A conversation that produces and maintains a repository's `AGENTS.md`: a lean (~60–120 line), verified root instruction file pointing agents to deeper repo-native standards on demand. The user brings rules they want followed — governance, security, standards — and the repository supplies the rest, verified.

Conversational always: show the exact proposed diff and require explicit user approval before modifying `AGENTS.md` or any other file. Never commit.

**Args:** intent (`setup` | `adopt` | `refresh` | `record` | `audit`); a target repo or path; extra source paths or URLs.

## Resolution rules

- Bare paths and `{skill-root}` (e.g. `references/best-practices.md`) resolve from this skill's installed directory.
- `{project-root}` → the nearest folder containing `_bmad/`, walking up from the working directory (in a linked git worktree, fall back to walking up from the parent of `git rev-parse --path-format=absolute --git-common-dir`), or the working directory when standalone.
- **Target** → the repository being described, defaulting to the working directory's repository. If it resolves to more than one working tree, or to one the user cannot commit in, ask before writing.

## On Activation

1. Resolve customization: `uv run "{project-root}/_bmad/scripts/resolve_customization.py" --skill "{skill-root}" --project-root "{project-root}" --key workflow`.
   - Script not found: BMad is not set up here. Offer to run the `bmad` skill's setup, installing `bmad` first if you do not have it, the way `{skill-root}/bmod.toml` says this skill was installed, then run the command again.
   - Any other failure: read `{skill-root}/customize.toml` directly and use defaults.

   Execute `{workflow.activation_steps_prepend}`; treat `{workflow.persistent_facts}` entries as standing context (`file:` = paths/globs to load, others verbatim).
2. Config: if `{project-root}/_bmad` exists, `uv run "{project-root}/_bmad/scripts/resolve_config.py" --project-root "{project-root}" --key core.output_folder --key modules.method.repo_topology` and read `{output_folder}` and `{repo_topology}` (`monorepo` or `polyrepo`, describing `{project-root}`). Standalone: skip; `{repo_topology}` is unset.
3. **Load `references/best-practices.md` and `references/template.md` before anything else.** Every decision below is made against them.
4. Detect intent, fold `{workflow.external_sources}` into the source list, execute `{workflow.activation_steps_append}`, and greet the user:
   - **setup** — no instruction file in the target carries meaningful content (scaffolding alone, empty headings, a comment, or a lone import line is not meaningful; when unsure, adopt so existing rules enter the ledger rather than getting dropped).
   - **adopt** — an existing `AGENTS.md` or vendor rule file has content without a prior verification provenance comment; treat it as the baseline and track every instruction in the ledger of step 1.
   - **refresh** — `AGENTS.md` already carries a verification provenance comment from an earlier run (or the user asks to refresh against recent changes).
   - **record** — the user reports an observed mistake agents made.
   - **audit** — re-verify, check size, and prune stale instructions.

   Surface and confirm any supplied intent that contradicts what detection finds (such as `setup` against a file with content) before proceeding.

## Setup, Adoption, and Refresh Steps

Do not write any file until step 5 receives explicit user approval.

### 1. Assess and report

Read `AGENTS.md`, harness or agent-specific rule files, docs folders, and any notes carrying lessons. Report what exists and how it measures up, per `references/best-practices.md`.

If legacy `<!-- bmad:context -->` / `<!-- /bmad:context -->` markers exist in `AGENTS.md`, note them and offer cleanly to remove them in the step 5 diff rather than confining edits between markers, preserving the user's surrounding instructions.

Existing instructions are the baseline being improved, never raw material to discard. Open a **ledger** with one entry per existing section and independently meaningful instruction, starting at `retain` or `rewrite` and naming what an agent would get wrong without it:

- Entries settle in steps 2–4 to `retain | rewrite | relocate | automate | delete`, each carrying its reason, evidence, risk if removed, relocation destination (if any), and approval flag.
- Deletion requires one of the four grounds in `references/best-practices.md`. Relocating into a file nothing loads or triggers is a deletion and needs its ground.
- Setup opens no ledger; refresh opens entries for lines it proposes to change or remove. Lessons found outside instruction files (a warning in a notes file) are ordinary candidates, not ledger entries.

If the target contains separable units — a workspace manifest listing members, or directories carrying their own build manifest — name them and ask whether this run covers the root only, all of them, or which. Absent that evidence, do not ask.

Sibling repositories are separate targets offered in turn. Look for siblings next to the target unless `{repo_topology}` is `monorepo` and the target is `{project-root}`; when unset or targeting another repo, confirm the layout with the user.

### 2. Ask what they bring

Ask for rules to follow regardless of what the repo contains: governance, security and compliance, coding standards, style guides, frozen areas. Ask for outside documents too — handbooks, wikis, architecture docs, MCP knowledgebases. Note the paths; do not read them yet.

Greenfield: this is the whole content. Brownfield: it is the half no scan reaches.

### 3. Discover and verify

Fan out with parallel subagents against what the sections need — executable config and CI for policy and automated checks, tracked source for conventions and boundaries, targeted history for constraints whose reason must still hold.

Inventory existing **Tier 1** and **Tier 2** repo-native standards so `AGENTS.md` stays lean (~60–120 lines) and links to them instead of duplicating their prose:

- **Tier 1 standards & runners:** `CONTRIBUTING.md`, `CODING_STANDARDS.md`, `TESTING.md`, `REVIEW.md`, `ARCHITECTURE.md`, `DESIGN.md`, `GLOSSARY.md`, `SECURITY.md`, deterministic runners and gates (`Makefile`, `justfile`, `.pre-commit-config.yaml`, `package.json`, `pyproject.toml`, CI config).
- **Tier 2 standards:** `docs/adr/` or `docs/decisions/`, `.github/PULL_REQUEST_TEMPLATE.md`, `.env.example`.

