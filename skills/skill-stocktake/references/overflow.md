# skill-stocktake — overflow

Moved out of `SKILL.md` to stay inside the 8000-char injection budget.
Results-record schema (upstream, with host paths generalized). The record
lives in the workspace, never inside the skill package. Inventory is
read-only and scoped to skill paths plus frontmatter; never read
credential, settings, or secret files during enumeration.

## Results Record Schema

`evaluated_at` must be the actual UTC time of evaluation completion
(`date -u +%Y-%m-%dT%H:%M:%SZ`), never a date-only approximation like
`T00:00:00Z`.

```json
{
  "evaluated_at": "2026-02-21T10:00:00Z",
  "mode": "full",
  "batch_progress": {
    "total": 80,
    "evaluated": 80,
    "status": "completed"
  },
  "skills": {
    "skills/skill-name/SKILL.md": {
      "path": "skills/skill-name/SKILL.md",
      "verdict": "Keep",
      "reason": "Concrete, actionable, unique value for X workflow",
      "mtime": "2026-01-15T08:30:00Z"
    }
  }
}
```

Field rules:

- `skills` is keyed by inventory path; the same keys are used across all
  batches and runs so merging never overwrites a different skill that shares
  a name. Existing name-keyed entries are normalized using their saved `path`.
- `batch_progress.evaluated` is the cumulative number of distinct evaluated
  paths, including saved batches; completion requires `evaluated == total`.
- A full-snapshot replace (new run or resume reconciliation) removes
  archived/deleted entries; chunk saves, completion updates, and Quick Scans
  merge instead of replacing.
- Usage fields, when present, are `null` for unmeasured — never coerced to
  `0`. A numeric `0` means a usage log exists and recorded no use.
