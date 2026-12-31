# Real job 45: shortcut folder to CSV (2026-12-29)

`python -m src.cli shortcut to-csv --src <folder> --out <out.csv>`
exports every `.url` / `.webloc` web shortcut in a folder to one
CSV (source/scheme/host/path) plus a beside `manifest.json` with
per-file status and SHA-256. Parsing is direct stdlib
`configparser` + `plistlib` (PSF); no code copied, no new
dependency. Query strings, fragments and userinfo are never
exported, so tokens in shortcut URLs cannot reach the CSV. Bad
files are recorded failed, other suffixes skipped, output inside
the source folder or non-`.csv` refused, cap 500 files. Local
files only, no network. Frontend entry still owed with the
workbench/backend line; not repayment of the old four.
