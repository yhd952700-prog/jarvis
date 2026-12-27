```bash
   # codebase scope
   cd <root> && cat <rules> && for f in <files...>; do echo "== $f"; cat -n "$f"; done
   # diff scope; numbers context and added lines with the new-file line
   cd <root> && cat <rules> && git diff -U50 <range> -- <files> | awk '/^@@/{split($3,a,/[+,]/);n=a[2];h=1;print;next} /^diff /{h=0} h&&/^[ +]/{printf "%5d %s\n",n++,$0;next} {print}'
   ```

Agents are read-only and must never edit files. In tools without
agents, run each mission as whatever prompt chain or subprocess the
tool supports; the contract is the same.

### Phase 3: Consolidation

Merge lint and agent findings. Deduplicate on file+line+issue; when
duplicates disagree on confidence, keep the block with the highest
score and its trace, never average scores. Keep at most 10
investigation targets, and renumber the agents' D-/I- blocks
consecutively. Findings below confidence 60 are suppressed.
Write the report in the format below.

## Output format

Use exactly this structure. Lint and qmllint findings are grouped by
rule with one mitigation each; only deep-analysis findings get a full
block, copied verbatim from the agents.

```
## QML Code Review Report

**Scope**: [diff: `git diff HEAD~1..HEAD` | files: <paths>]
**Files reviewed**: N
**Issues found**: N (M from lint, K from deep analysis)
**Agents**: N (shards ... | inline)
**qmllint**: [ran / not available / failed]

---

### Lint findings

| Rule | Count | Locations | Mitigation |
|---|---|---|---|
| IMP-2 Versioned import | 3 | `Main.qml:1,2`, `Panel.qml:1` | Drop the version numbers. |
| ... | | | |

---

### Deep analysis findings

<[D-NNN] blocks from the agents>

---

### Investigation targets (human verification needed)

<[I-NNN] blocks from the agents, at most 10>

---

### Summary

| Category | Lint | Deep | Investigate | Total |
|---|---|---|---|---|
| ... | N | N | N | N |
| **Total** | **M** | **K** | **I** | **N** |

Findings below confidence 60 are suppressed.
```

## References

- `references/agent-rules.md` -- agent missions A1-A7 and the agent
  output format (read by the agents, not the orchestrator)
- `references/qt-qml-review-checklist.md` -- rationale for every
  linter rule (human reference, not loaded during a review)
- `references/lint-scripts/qt_qml_lint.py` -- single-pass linter,
  `--summary` for grouped output, `--diff=<range>` for changed lines
  only, `--qmllint` to merge qmllint, `--json` for tooling

---

Copyright (C) 2026 The Qt Company.
