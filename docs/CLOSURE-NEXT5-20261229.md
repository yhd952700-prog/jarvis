# Closure next5 — fourth batch of real jobs API-connected (2026-12-29)

Half-finished stock: catalog 69 real jobs, 36 API-connected, 33
honest 501, frontend entry still 0. This batch truly connects 12
more existing job functions (no new parser, no copied code, zero
new dependencies): opml-to-csv, mbox-to-csv, tsv-to-csv,
epub-to-csv, wav-to-csv, tar-to-csv, zip-to-csv, cert-to-csv,
shortcut-to-csv, env-to-csv, desktop-to-csv, reg-to-csv.
Catalog now: total 69, api_connected 48, api_pending 21,
frontend_connected 0. Next4 guard's still-pending example moved
from opml (now connected) to service-to-csv.

Same-batch closure fix: after rebase, neighbour SBOM guard was
red again (python-ulid added by patrol takeover28 without SBOM
regeneration — recurrence); SBOM truly regenerated 1079 -> 1080
components, pinned 317, `--check` rc0. Patrol adding a library
must regenerate SBOM in the same batch.

Guard `tests/test_closure_next5_guard.py` red 3 -> green 3, true
runs in isolated temp dirs (opml/tsv Chinese fixtures content
asserted, zip inventory, env keys exported with secret value
never leaking; service still honestly pending); neighbours
next4 + next3 + api1 + next2 + sbom1 guards 18 passed total
(--noconftest, CI terminal unverified). Blind draw seed20261229
picked csv-to-json (already connected) and desktop-to-csv from
the new batch: blind true-run converted=1, Chinese name in CSV,
Exec command never exported. Ruff F,E9 clean.

Half-finished labelled: merged local only, not pushed public, CI
unverified, frontend entry still 0, Hughes still cannot click --
not repayment. Old four still owed. Next batches keep connecting
the remaining 21 pending jobs, then the frontend entry
(workbench-ui singleton, beauty line).
