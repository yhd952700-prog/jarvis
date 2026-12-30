# Real job 46: env folder keys to CSV (2026-12-29)

`python -m src.cli env to-csv --src <folder> --out <out.csv>`
exports every key in a folder of `.env` / `.env.*` / `*.env`
files to one CSV (source/key/has_value) plus a beside
`manifest.json` with per-file status and SHA-256. Parsing goes
through the existing sole authority
`src.common.env_file.parse_env_text`, which delegates to
python-dotenv (BSD-3-Clause, already declared); no code copied,
no new dependency. Values are never exported, so secrets in an
env file cannot reach the CSV or manifest. Bad files are
recorded failed, other names skipped, output inside the source
folder or non-`.csv` refused, cap 500 files. Local files only,
no network. Frontend entry still owed: per Hughes 2026-12-29
20:53 repayment order this is a half-finished debt until the
46 jobs are wired to a backend API for the frontend entry
(UI belongs to the beauty line) and Hughes can click it; not
repayment of the old four.
