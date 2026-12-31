# Real job 11: text merge (2026-12-29)
`python -m src.cli text merge --src <folder> --out <file.md>` merges .txt/.md notes in name order under per-file headings + `<out>.manifest.json` (per-file/output sha256, failed/skipped counts). Stdlib only (PSF), zero new dependency, judgement layer 0. Frontend entry still owed with workbench line.
