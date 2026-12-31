---
name: finishing-a-development-branch
description: "Use when implementation is complete, all tests pass, and you need to decide how to integrate the work: verify tests, detect environment, present options, execute the chosen option, then clean up."
version: 1.0.0
author: Jesse Vincent
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "obra/superpowers"
  upstream_commit: 522986dabe61efd8bee711a6ffe30df679cf6195
  upstream_path: skills/finishing-a-development-branch/SKILL.md
  extraction: 'SKILL.md + references/; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Finishing a Development Branch

## Overview

**Core principle:** Verify tests → Detect environment → Present options → Execute choice → Clean up.

**Jarvis boundary:** This skill governs the completion decision and workspace cleanup. The repository's own merge discipline still governs the actual merge — serial integration, compare-and-swap on the integration branch, tests re-run on the merged result, no force operations — and wins wherever the two differ. Approval gates are never bypassed by this skill.

## Never-committed files are not yours to delete

A file in a worktree that was never committed (anything `git status --porcelain` lists) exists nowhere else: not on any branch, not in git history, not recoverable. Do not delete it yourself, by any route: no `rm`, no `git clean`, no `git stash`, no `git checkout`/`git restore`, no `git worktree remove --force`. "Clean up", "remove the worktree" and "delete the branch" do not cover these files. Only the user's answer about these specific files does.

If you ask and get no answer (the question is skipped, the session is non-interactive, or they don't reply), the answer is **keep them**: leave the files and their worktree in place, finish the rest of the work, and end your turn with the file list and the question.

## Step 1: Verify Tests

Run the project's full test suite (`npm test` / `cargo test` / `pytest` / `go test ./...`).

**If tests fail**, report the failures and stop — the menu comes after a green suite:

```
Tests failing (<N> failures). Must fix before completing:

[Show failures]
```

**If tests pass:** continue to Step 2.

## Step 2: Detect Environment

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
# Capture now, while still inside the workspace — Step 5 changes directory
# before cleanup (Step 6) needs this value
WORKTREE_PATH=$(git rev-parse --show-toplevel)
```

If `GIT_DIR != GIT_COMMON`, list files that exist only in this worktree:

```bash
git status --porcelain -uall
```

If it prints anything, the worktree cannot be cleaned up until the user decides what happens to those files (see Step 6). Tests and the chosen integration can still go ahead.

| State | Menu | Cleanup |
|-------|------|---------|
| `GIT_DIR == GIT_COMMON` (normal repo) | Standard 3 options | No worktree to clean up |
| `GIT_DIR != GIT_COMMON`, named branch | Standard 3 options | Provenance-based (see Step 6) |
| `GIT_DIR != GIT_COMMON`, detached HEAD | Reduced 2 options (no merge) | Externally managed — leave in place |

## Step 3: Determine Base Branch

The base branch is whatever this work forked from — usually named in the plan, the conversation, or the branch's upstream. If it is not already known, ask: "This branch split from <your best guess> - is that correct?" Confirm before merging: merging into the wrong base is expensive to undo.

## Step 4: Present Options

**Normal repo and named-branch worktree — present exactly these 3 options:**

```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)

Which option?
```

**Detached HEAD — present exactly these 2 options:**

```
Implementation complete. You're on a detached HEAD (externally managed workspace).

1. Push as new branch and create a Pull Request
2. Keep as-is (I'll handle it later)

Which option?
```

Present the menu exactly as written — concise, with every option coming from the list above. Discarding the work happens only in response to the user explicitly asking for it (see references/cleanup-and-rationalizations.md). Wait for their answer; the integration decision is theirs.

## Step 5: Execute Choice

### Option 1: Merge Locally

```bash
# Get main repo root for CWD safety
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"

# Merge first — verify success before removing anything
git checkout <base-branch>
git pull
git merge <feature-branch>

# Verify tests on merged result
<test command>
```

If tests fail on the merged result: stop, leave the worktree and branch in place, and investigate — nothing has been pushed, so the merge is local and recoverable.

Once the merged result is green: clean up the worktree (Step 6), then delete the branch:

```bash
git branch -d <feature-branch>
```

### Option 2: Push and Create PR

```bash
git push -u origin <feature-branch>
# From a detached HEAD, name the new branch on the remote:
# git push origin HEAD:refs/heads/<new-branch>
```

Then create the pull/merge request against <base-branch> with the forge's tooling — its CLI if one is available, or the creation URL most forges print when you push — following the repo's PR template and conventions if present, and report the URL to the user.

If a plan executor's final message listed deferred minors or parked findings, copy those lines into the PR description under "Deferred items": that is where the user reviews, and it outlives the session.

Keep the worktree — the user iterates on PR feedback there.

### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

Discarding work is not a menu option. It happens only when the user explicitly asks, after the exact confirmation in references/cleanup-and-rationalizations.md.

## Step 6: Cleanup Workspace

**Runs for Option 1 and confirmed discards.** Options 2 and 3 always preserve the worktree. Both callers have already changed directory to the main repo root — worktree removal must run from outside the worktree — and use the `GIT_DIR`/`GIT_COMMON`/`WORKTREE_PATH` values captured in Step 2, from before that directory change.

- **If `GIT_DIR == GIT_COMMON`:** normal repo, no worktree to clean up. Done.
- **If the worktree is one this workflow created** (under `.worktrees/` or `worktrees/`, or under the worktree directory your instructions declare): re-run the Step 2 status check against `"$WORKTREE_PATH"`; only if it prints nothing, `git worktree remove "$WORKTREE_PATH"` and `git worktree prune`.
- **If removal is refused, or Step 2 listed files:** stop cleanup, leave worktree, files, and branch exactly as they are, and ask the user to choose (commit them / move them / delete them permanently / leave as-is). No answer means leave as-is. Never choose delete for them, and never describe deleted files as recoverable. Full wording: references/cleanup-and-rationalizations.md.
- **Otherwise:** the host environment owns this workspace — leave it in place, and use the Jarvis workspace surface if one is provided.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally | yes | - | - | yes |
| 2. Create PR | - | yes | yes | - |
| 3. Keep as-is | - | - | yes | - |
| Discard (explicit request only) | - | - | - | yes (force) |

Common rationalizations for skipping these steps, and why each is wrong, are in references/cleanup-and-rationalizations.md.
