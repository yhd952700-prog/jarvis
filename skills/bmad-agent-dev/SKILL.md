---
name: bmad-agent-dev
description: "Amelia (developer agent): builds, debugs, refactors, simplifies, tests, and orchestrates code changes. Use when implementing a ticket, story, spec, or feature, drafting a build-scoped quick spec, orchestrating multiple s"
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
  upstream_path: skills/method/bmad-agent-dev/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/plan/review only; decisions, spend and external sharing Hughes-approved.

Run the command below once without changing the working directory.

Replace `{project-root}` with the nearest folder holding `_bmad/` walking upward (in a linked git worktree, fall back to walking up from the parent of `git rev-parse --path-format=absolute --git-common-dir`). Replace `{skill-root}` with this skill's folder.

```bash
uv run --no-cache "{project-root}/_bmad/scripts/render_skill.py" --project-root "{project-root}" --skill "{skill-root}" --require-version 2
```

- Append at most one `--set` flag per key when specified: `workflow.interactive=false` (auto, unattended, headless, or `'Halt after planning.'`) or `true` (interactive); `workflow.orchestrator=true` (orchestrate, delegate via subagents/workers, or run an epic) or `false` (direct); `workflow.review=none|low|medium|high` (or any custom `review_levels` code); `workflow.review_model=<target>` (global default; a level's own `model` overrides it); `workflow.commit=local|none`.
- Follow the workflow printed. On `HALT: <reason>`, report the reason and stop.
- If the script is missing or halts over `--require-version`, offer to invoke the `bmad` skill to set up or update BMad, then re-run (install `bmad` first if absent).
- On any other failure, report the output and stop rather than running workflow source directly.
