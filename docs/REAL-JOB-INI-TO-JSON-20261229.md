# REAL-JOB INI to JSON 2026-12-29 (line4 job 25)

Entry: `python -m src.cli ini to-json --src <文件夹> --out <输出文件夹>`

Folder of .ini/.cfg files -> one .json each + manifest.json
(source/output SHA-256, corrupt file failed not abort, non-ini/cfg
skipped, output-inside-source refused, cap 500, duplicate stem _2).
Sections become objects in file order, [DEFAULT] emitted once as its
own object (not smeared into every section), key case preserved,
interpolation off so a literal % stays literal, strict duplicate
section/key fails, valueless key becomes null.

Mature code: Python standard library configparser (PSF License,
ships with CPython) parses; zero copy, zero new dependency, no
self-built INI parser. Judgement layer 0; backend+CLI true
connection. Frontend entry still owed with workbench/backend line.
Trade is only one of the jobs, not a singled-out core.
Unverified: CI terminal, full conftest, Windows real machine,
Hughes visual, frontend entry.
