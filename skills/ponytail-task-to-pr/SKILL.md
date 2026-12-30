---
name: ponytail-task-to-pr
description: "Turns a task into a GitHub PR, then reviews and fixes it until nothing is left: worktree, branch, code, tests, PR, and up to 10 review rounds, each with a fresh ponytail-review agent that posts inline comments, which get fixed, answered and resolved. Pushes and posts on GitHub, so run it only when t"
version: 1.0.0
author: DietrichGebert
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "DietrichGebert/ponytail"
  upstream_snapshot: "2026-12-30 local snapshot (no .git, commit not recorded)"
  upstream_path: skills/ponytail-task-to-pr/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Task to PR

Take one task from request to a clean, reviewed PR. Leave the PR open for
the user to merge.

Needs git, a GitHub repo, the `gh` CLI signed in, and the `ponytail-review`
skill, which ships with ponytail.

## 1. Get the task

- Argument is a link to an open PR: continue that PR, open no new one. The
  task is what is still open on it. Read it with `gh pr view <n> --comments`.
  Step 2: work on the PR's branch, in the worktree that already has it
  (`git worktree list`), else in a new worktree; create no branch. Skip
  step 3. Step 4: fill the decisions list from findings already rejected on
  the PR, start the round counter one past the highest
  `ponytail-review (round N)` there, do 4b and 4c first, then go on with 4a.
- Argument is a URL or ticket ID: read the ticket. GitHub issue:
  `gh issue view <n> --comments`. Any other system (BrainJar, Notion, Linear,
  Jira, ...): use the connector or MCP tool for it. No tool for that system:
  ask the user to paste the ticket text. Never guess ticket content.
- Argument is plain text, or there is no argument: the task is that text plus
  what was discussed in the conversation.
- Restate the task in one or two sentences and give the plan in plain words.
  Say that the plan includes pushing the branch, opening the PR, publishing
  reviews, and replying to and resolving comments on GitHub. Wait for the
  user's go, then carry out the approved workflow. Ask before expanding its
  scope.

## 2. Worktree and branch

- Reuse the current checkout if it is a linked worktree. Compare the absolute
  paths from `git rev-parse --path-format=absolute --git-dir --git-common-dir`.
  Different paths identify a linked worktree.
- Otherwise create a worktree from the up-to-date default branch: with your
  host's worktree tool if it has one, else `git worktree add`. If your host
  can link a worktree or PR to the chat (Codex desktop: `create_attachment`),
  do it.
- Always create a feature branch. Follow the repo's branch naming if it has
  one, else `feat/<ticket-id>-<short-slug>` or `fix/<short-slug>`.

## 3. Implement and open the PR

- Implement the task. Run the tests and linters the repo has. Gate on exit
  code.
- Commit, push, and open the PR with `gh pr create --body-file "<file>"`.
  Follow the repo's PR template. Include what changed, why, how it was tested,
  and a link to the ticket if there is one.

Continued in `references/overflow.md`.
