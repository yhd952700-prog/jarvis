# Real job 31: RSS/Atom feed files to CSV (2026-12-29)

Folder of saved feed files (.rss/.atom/.xml) -> one CSV, one row per
entry (feed_title/title/link/published/summary/entry_id/source),
deduped by entry id (fallback link), first copy wins, duplicates
counted. Local files only, nothing fetched.

- Entry: `python -m src.cli feeds to-csv --src <文件夹> --out <输出.csv>`
- Parser: feedparser (BSD-2-Clause, already declared in pyproject +
  NOTICE) used directly; no code copied, no new dependency, no
  self-built feed parser. Judgement layer: 0.
- Bad/no-entry files recorded failed, non-feed files skipped,
  output inside source / non-.csv refused, caps 500 files /
  10000 entries, `manifest.json` beside output with per-file and
  output SHA-256.
- Frontend entry still owed with workbench/backend line.
