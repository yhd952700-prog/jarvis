# Closure next4 — third batch of real jobs API-connected (2026-12-29)

Half-finished stock: catalog grew to 69 real jobs (stl added after
next3), 24 API-connected, 45 honest 501, frontend entry still 0.
This batch truly connects 12 more existing job functions (no new
parser, no copied code, zero new dependencies): yaml-to-json,
toml-to-json, xml-to-json, ini-to-json, csv-to-json, sqlite-to-csv,
bookmarks-to-csv, feeds-to-csv, subtitles-to-csv, gpx-to-csv,
geojson-to-csv, har-to-csv. Catalog now: total 69, api_connected
36, api_pending 33, frontend_connected 0.

Same-batch closure fix: neighbour SBOM guard was red on base
(sqids added by patrol takeover27 without SBOM regeneration);
SBOM truly regenerated 1078 -> 1079 components, pinned 316,
`--check` rc0. Patrol adding a library must regenerate SBOM in
the same batch — recurrence noted, not hidden.

Guard `tests/test_closure_next4_guard.py` red 3 -> green 3, true
runs in isolated temp dirs (yaml/csv/bookmarks/geojson with
Chinese fixtures, output content asserted; opml still honestly
pending); neighbours next3 + api1 + next2 + sbom1 guards 15
passed total (--noconftest, CI terminal unverified). Blind draw
seed20261229 picked hosts-to-csv, still honestly pending; sqlite
blind true-run converted=1 with Chinese table content in CSV.
Ruff F,E9 clean.

Half-finished labelled: merged local only, not pushed public, CI
unverified, frontend entry still 0, Hughes still cannot click --
not repayment. Old four still owed. Next batches keep connecting
the remaining 33 pending jobs, then the frontend entry
(workbench-ui singleton, beauty line).
