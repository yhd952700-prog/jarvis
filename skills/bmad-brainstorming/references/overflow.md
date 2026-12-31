- Trade ideas together as Creative Partners: `references/mode-partner.md`.
- Explicitly delegate ideation ("ideate for me"): `references/mode-autonomous.md`.
- Browse techniques, pick categories, or invent custom techniques: `references/techniques.md`.
- Narrow, cluster, or evaluate candidates: `references/converge.md`.
- Resume an unfinished session: `references/resume.md`.
- Synthesize and wrap up: `references/finalize.md`.

## Session Log (`ideas.py`)

`{doc_workspace}/ideas.md` is the durable, lean Markdown record for resume, downstream handoff, and wrap-up. During the session, keep it append-only: log every idea, decision, insight, direction, key question, and technique shift quietly as it happens (skip small talk and your own prompts). Always record authorship (`"by": "user"` for user ideas, `"by": "coach"` for coach ideas) so authorship stays accurate if stances shift. At wrap-up, `ideas.py finalize` prepends a clear Final Summary and a deterministic line-numbered Table of Contents above the preserved log so downstream agents can read just the section they need.

Pass text through `--input` JSON rather than double-quoted shell flags so literal dollar amounts (`$600`, `$0`), quotes, and backticks are never expanded by the shell. Use a single-quoted heredoc (`--input - <<'EOF'`) on POSIX shells, or write a UTF-8 JSON file and pass `--input <path>` on shells without quoted heredocs:

```bash
uv run "{skill-root}/scripts/ideas.py" --project-root "{project-root}" start --folder "{doc_workspace}" --input - <<'EOF'
{"topic": "...", "goal": "...", "mode": "facilitator"}
EOF
uv run "{skill-root}/scripts/ideas.py" --project-root "{project-root}" add --folder "{doc_workspace}" --input - <<'EOF'
[{"type": "technique", "text": "started <name>"}, {"type": "idea", "by": "user", "text": "..."}]
EOF
uv run "{skill-root}/scripts/ideas.py" --project-root "{project-root}" set --folder "{doc_workspace}" --input - <<'EOF'
{"key": "mode", "value": "partner"}
EOF
uv run "{skill-root}/scripts/ideas.py" --project-root "{project-root}" finalize --folder "{doc_workspace}" --input - <<'EOF'
{"summary": "...", "chosen": ["..."], "secondary": ["..."], "constraints": ["..."], "open_questions": ["..."]}
EOF
```

Valid `type` values are `idea`, `insight`, `question`, `decision`, `direction`, and `technique` (omit `type` for a plain note).

To change the technique catalog, favorites, additional techniques, output paths, completion hook, or external handoffs, invoke the `bmad-customize` skill naming `workflow.brain_methods`, `workflow.favorite_techniques`, `workflow.additional_techniques`, `workflow.output_dir`, `workflow.output_folder_name`, `workflow.on_complete`, or `workflow.external_handoffs`.
