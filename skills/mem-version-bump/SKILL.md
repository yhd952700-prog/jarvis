---
name: mem-version-bump
description: "Maintainer release workflow for the thedotmack/claude-mem repository only. Handles version increments across package.json, marketplace.json, plugin.json manifests, build verification, git tagging, Git"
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
  upstream_path: plugin/skills/version-bump/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Jarvis memory data face only; hooks/scripts/telemetry not extracted, no external upload, privacy scope respected; destructive/account/external actions Hughes-approved.

# Version Bump & Release Workflow

**IMPORTANT:** Plan and write detailed release notes before starting.

Include the pending Unreleased section at the top of `docs/CHANGELOG.md` in the next GitHub release notes; remove that section after those notes are published, before regenerating the changelog.

**CRITICAL:** Commit EVERYTHING (including build artifacts). At the end of this workflow, NOTHING should be left uncommitted or unpushed. Run `git status` at the end to verify.

## Scope — check this first

This workflow is for **one repository and one npm package**: `thedotmack/claude-mem`,
published as `claude-mem`. It is not a general release recipe. Do not adapt any
step of it to another repository or package.

Before doing anything else, run:

```bash
git remote get-url origin   # must be github.com/thedotmack/claude-mem(.git)
node -p "require('./package.json').name"   # must print claude-mem
```

If either check fails, stop and tell the user this skill does not apply here.

## Preparation

1.  **Analyze**: Determine if the change is **PATCH** (bug fixes), **MINOR** (features), or **MAJOR** (breaking).
2.  **Environment**: The repository is `thedotmack/claude-mem`, confirmed by the scope check above.
3.  **Paths — every file that carries the version string**:
    - `plugin/package.json` — bundled plugin runtime deps
    - `.claude-plugin/marketplace.json` — version inside `plugins[0].version`
    - `.claude-plugin/plugin.json` — top-level Claude-plugin manifest
    - `plugin/.claude-plugin/plugin.json` — bundled Claude-plugin manifest
    - `.codex-plugin/plugin.json` — Codex-plugin manifest
    - `plugin/.codex-plugin/plugin.json` — bundled Codex-plugin manifest
    - `plugin/.devin-plugin/plugin.json` — bundled Devin plugin manifest
    - `.qoder-plugin/plugin.json` — Qoder plugin manifest
    - `plugin/.qoder-plugin/plugin.json` — bundled Qoder plugin manifest
    - `openclaw/openclaw.plugin.json` — OpenClaw plugin manifest
    - `server.json` — MCP Registry listing: the top-level version and `packages[0].version`
    - `.grok-plugin/plugin.json` — Grok plugin manifest
    - `claude-mem-cursor/.cursor-plugin/plugin.json` — Cursor plugin manifest
    - `claude-mem-cloud/.cursor-plugin/plugin.json` — hosted Cursor connector manifest
    - `claude-mem-grok-bot/.cursor-plugin/plugin.json` — Grok Bot Cursor plugin manifest
    - `dsh/package.json` — bundled DSH plugin package
    - `plugin/server-runtime/package.json` — private server-runtime dependency workspace
    - `plugin/bun.lock` — the `server-runtime` workspace entry carries the same version (not a manifest, but `git grep` lists it)
    - `README.md` — the version badge (`version-X.Y.Z-green`), not a `"version"` key

    Verify coverage before editing: `git grep -l "\"version\": \"<OLD>\""` should list the JSON manifests above plus `plugin/bun.lock`, and `git grep -n "version-<OLD>-green"` the README badge. If a new manifest has been added since this doc was last updated, update this list.

## GitHub release request

After the reviewed release commit reaches `main`, the repository owner can
perform the tagging, GitHub release and npm publication steps through GitHub.
Put the release notes under `## [Unreleased]` in `docs/CHANGELOG.md` before
merging. Create the branch `release/publish/vX.Y.Z` at that exact main commit.
The request workflow creates the annotated tag, publishes those notes, and
starts `npm-publish.yml` on the tag. A retry verifies the existing tag and
reports any publisher run already in progress or awaiting recovery.

Watch the tagged publisher, verify the exact version, latest and provenance,
then regenerate the changelog and promote the verified version as described
below. Keep the request branch until its workflow has completed.

## Workflow
