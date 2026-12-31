# Closure next6 — fifth batch of real jobs API-connected (2026-12-29)

Half-finished stock: catalog 69 real jobs, 48 API-connected, 21
honest 501, frontend entry still 0. This batch truly connects 12
more existing job functions (no new parser, no copied code, zero
new dependencies): service-to-csv, cron-to-csv, hosts-to-csv,
patch-to-csv, log-to-csv, torrent-to-csv, cue-to-csv, m3u-to-csv,
kml-to-csv, svg-to-csv, tcx-to-csv, musicxml-to-csv.
Catalog now: total 70 (ply-to-csv added by wiring73 during
this batch), api_connected 60, api_pending 10,
frontend_connected 0. Next4/next5 guards' still-pending example
moved from service (now connected) to xspf-to-csv.

SBOM `--check` rc0 as-is this batch (1080 components, pinned 317);
no library added, no regeneration needed. Sparse tree initially
missed requirements.txt/oss-registry.yaml; patterns completed and
the check re-run honestly, not skipped.

Guard `tests/test_closure_next6_guard.py` red 3 -> green 3, true
runs in isolated temp dirs (service Chinese fixture, ExecStart
token never leaking; hosts comment secret never leaking; m3u/svg
inventories); neighbours next5 + next4 + next3 + next2 + sbom1
guards 16 passed total (--noconftest, CI terminal unverified).
Blind draw seed20261229 picked csv-to-json (already connected);
cue-to-csv from the new batch blind true-run ok, Chinese title in
CSV. Ruff F,E9 clean.

Half-finished labelled: merged local only, not pushed public, CI
unverified, frontend entry still 0, Hughes still cannot click --
not repayment. Old four still owed. Remaining 10 pending:
xspf/xmp/fb2/osm/tmx/dae/gltf/obj/stl/ply-to-csv, then the frontend
entry (workbench-ui singleton, beauty line).
