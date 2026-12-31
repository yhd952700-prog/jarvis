# REAL-JOB TOML to JSON 2026-12-29 (line4 job 23)

Entry: `python -m src.cli toml to-json --src <文件夹> --out <输出文件夹>`

Folder of .toml config files -> one .json each + manifest.json
(source/output SHA-256, bad file failed not abort, non-toml skipped,
output-inside-source refused, cap 500, duplicate stem _2, TOML
date/time rendered ISO-8601).

Mature code: Python standard library tomllib (PSF License, CPython
built-in) parses; zero copy, zero new dependency, no self-built
TOML parser. Judgement layer 0; backend+CLI true connection.
Frontend entry still owed with workbench/backend line.
Trade is only one of the jobs, not a singled-out core.
Unverified: CI terminal, full conftest, Windows real machine,
Hughes visual, frontend entry.
