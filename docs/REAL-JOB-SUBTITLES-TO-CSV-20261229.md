# Real job 32: subtitles folder to CSV (2026-12-29)

Folder of subtitle files (.srt/.vtt/.ass/.ssa) exported to one CSV,
one row per cue (start_ms/end_ms/start/end/text/style/source),
comment cues skipped and counted, bad/no-cue files recorded failed,
non-subtitle skipped, output-in-source and non-.csv refused, caps
500 files / 100000 cues, manifest.json beside output with per-file
cues and SHA-256 plus output SHA-256.

Entry: `python -m src.cli subtitles to-csv --src <folder> --out <csv>`

Mature code direct: pysubs2 (MIT, pyproject + NOTICE already
declared as the SRT/VTT subtitle authority), zero copied code, zero
new dependency, no hand-written subtitle parser. Backend + CLI true
connection; frontend entry still owed with the workbench line.
