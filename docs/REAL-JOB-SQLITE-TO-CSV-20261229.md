# REAL-JOB SQLite to CSV 2026-12-29 (line4 job 27)

Entry: `python -m src.cli sqlite to-csv --src <文件夹> --out <输出文件夹>`

Folder of .db/.sqlite/.sqlite3 files -> one `<stem>__<table>.csv`
per user table (views and sqlite_% internals excluded, read-only
open) + manifest.json (source/output SHA-256, table/row counts,
corrupt or table-less database failed not abort, non-db skipped,
output-inside-source refused, cap 500 files/500 tables, duplicate
output name _2). BLOB cells export as `base64:<data>`, NULL empty.

Mature code: Python standard library sqlite3 + csv (PSF License,
ships with CPython); zero copy, zero new dependency, no self-built
database/CSV parser. Judgement layer 0; backend+CLI true
connection. Frontend entry still owed with workbench/backend line.
Trade is only one of the jobs, not a singled-out core.
Unverified: CI terminal, full conftest, Windows real machine,
Hughes visual, frontend entry.
