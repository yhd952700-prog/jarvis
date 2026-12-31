---
name: bmad-distill
description: "Condenses whole sources and collections into cited notes. Use when the user says \"distill this\", \"ingest this transcript\", \"what came out of this meeting\", \"make notes from this thread or memo\", \"summarize this report en"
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
  upstream_path: skills/core-tools/bmad-distill/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/plan/review only; decisions, spend and external sharing Hughes-approved.

If no input was supplied:

- In an interactive session, ask what to distill.
- In a headless or unattended run, report the missing input and stop.

Once you have input, run the following command exactly once without changing the current working directory.

If the user or caller specifies a purpose, append the matching option to the command.

- **Decisions and action items** (e.g., call transcripts or meeting minutes) — `--set workflow.purpose=coordination`.
- **The main ideas and what supports them** (e.g., deep research outputs or raw brainstorming logs) — `--set workflow.purpose=understanding`.

Replace `{project-root}` with the nearest folder containing `_bmad/`, from the working directory upward (in a linked git worktree, fall back to walking up from the parent of `git rev-parse --path-format=absolute --git-common-dir`).
Replace `{skill-root}` with the absolute path to this skill's directory.

```bash
uv run --no-cache "{project-root}/_bmad/scripts/render_skill.py" --project-root "{project-root}" --skill "{skill-root}" --require-version 2
```

- The command prints the skill's workflow: follow it. `HALT: <reason>`: report the reason and stop.
- If the script does not exist, or it halts over `--require-version`, BMad is missing or out of date in this project. Offer to set it up using the `bmad` skill, then run the command again. If you do not have the `bmad` skill, offer to install it first.
- On any other output or failure, including `uv` being unavailable, report the command output and stop. Do not run any workflow source directly.
