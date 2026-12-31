# Real job 50: cron to-csv (2026-12-29)

Folder of `.crontab`/`.cron` files -> CSV schedule inventory + manifest.json.
CLI: `cron to-csv --src <folder> --out <file.csv>`.
Catalog: `cron-to-csv` (50 total), api/frontend not connected yet.
Only source/schedule/kind/has_command exported; command text and env
values never exported. Bad file recorded failed, never aborts. Output
inside source refused. stdlib PSF, no new dependency.
Half-finished: frontend entry owed, not repayment.
