# REAL-JOB CSV to JSON 2026-12-29 (line4 job 26)

Entry: `python -m src.cli csv to-json --src <文件夹> --out <输出文件夹>`

Folder of .csv files -> one .json each (list of row objects keyed by
the header row, values kept as exact strings, no type guessing) +
manifest.json (source/output SHA-256, row count, corrupt file failed
not abort, non-csv skipped, output-inside-source refused, cap 500,
duplicate stem _2). No header, duplicate header name, or a ragged
row fails that file honestly; BOM tolerated via utf-8-sig.

Mature code: Python standard library csv (PSF License, ships with
CPython) parses via DictReader; zero copy, zero new dependency, no
self-built CSV parser. Judgement layer 0; backend+CLI true
connection. Frontend entry still owed with workbench/backend line.
Trade is only one of the jobs, not a singled-out core.
Unverified: CI terminal, full conftest, Windows real machine,
Hughes visual, frontend entry.
