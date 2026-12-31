---
name: gh-address-comments
description: "Help address review/issue comments on the open GitHub PR for the current branch using gh CLI; verify gh auth first and prompt the user to authenticate if not logged in."
version: 1.0.0
author: OpenAI
license: Apache-2.0
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "openai/skills"
  upstream_commit: 49f948faa9258a0c61caceaf225e179651397431
  upstream_path: skills/.curated/gh-address-comments/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# PR Comment Handler

Guide to find the open PR for the current branch and address its comments with gh CLI.

Prereq: ensure `gh` is authenticated (the user runs `gh auth login` once; never handle their credentials), then confirm with `gh auth status`.

## 1) Inspect comments needing attention
- Resolve the PR: `gh pr view --json number,url,title`
- Fetch review threads and comments: `gh api repos/{owner}/{repo}/pulls/<number>/comments --paginate` and `gh pr view <number> --json reviews,comments`
- Group by thread, note resolved/outdated state, and link each item to its file and line

## 2) Ask the user for clarification
- Number all the review threads and comments and provide a short summary of what would be required to apply a fix for it
- Ask the user which numbered comments should be addressed

## 3) If user chooses comments
- Apply fixes for the selected comments

Notes:
- If gh hits auth/rate issues mid-run, prompt the user to re-authenticate with `gh auth login`, then retry.
