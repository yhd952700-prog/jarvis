# Overflow (moved from SKILL.md, 8000-char budget)

  wrong. If you do edit an existing description, call it out separately in the summary.

## Common Mistakes and Red Flags

| Mistake | Fix |
|---------|-----|
| Imposing a generic doc template | Read existing docs first; mirror the project's layout, mechanism, and shape |
| Guessing a column's meaning from its name | Trace it through `ref()`/`source()` to the origin |
| Auditing a stale manifest | Run `dbt parse` first — the audit is only as fresh as `target/manifest.json` |
| Inventing `unique`/`not_null` tests | Only add a test the SQL clearly makes safe; otherwise document and flag it |
| Documenting the whole project at once | One folder per pass; keep the review diff reviewable |
| Committing the changes | Always hand back the diff — never commit or push unless asked |
