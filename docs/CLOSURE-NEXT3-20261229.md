# Closure next3 — second batch of real jobs API-connected (2026-12-29)

Half-finished stock: 67 real jobs run via CLI, but only 12 were
API-connected; the other 55 returned honest 501 and the frontend
entry is still 0. This batch truly connects 12 more existing job
functions (no new parser, no copied code, zero new dependencies):
images-contact-sheet (cols bounded 1..12), images-to-pdf,
images-strip-metadata, pdf-split, sheets-to-csv, contacts-to-csv,
contacts-merge, calendar-to-csv, calendar-merge, mail-to-csv,
plist-to-json, json-to-csv. Catalog now: total 67, api_connected
24, api_pending 43, frontend_connected 0.

Guard `tests/test_closure_next3_guard.py` red 3 -> green 3, true
runs in isolated temp dirs (contacts/calendar/json/sheets with
Chinese fixtures, output content asserted); neighbours api1 +
closure next2 + sbom1 guards 12 passed total (--noconftest, CI
terminal unverified). Blind draw seed20261229 picked csv-to-json,
still honestly pending.

Half-finished labelled: merged local only, not pushed public, CI
unverified, frontend entry still 0, Hughes still cannot click --
not repayment. Old four still owed. Next batches keep connecting
the remaining 43 pending jobs, then the frontend entry.
