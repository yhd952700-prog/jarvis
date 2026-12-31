# Real job 5: QR batch (2026-12-29)
Entry: `python -m src.cli qr batch --src <list.csv> --out <folder>`
CSV `name,content` rows -> one QR PNG per row + manifest.json
(per-row output sha256, bad rows failed not abort, dup names deduped,
filename sanitized, cap 500 rows).
Mature code direct use: qrcode (BSD-3-Clause, declared pyproject,
NOTICE registered this batch), zero copied code, zero new dependency,
zero new judgement. Frontend entry still owed with workbench line.
