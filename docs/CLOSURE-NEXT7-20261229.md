# Closure next7 — final batch of real jobs API-connected (2026-12-29)

Half-finished stock: catalog 70 real jobs, 60 API-connected, 10
honest 501, frontend entry still 0. This batch truly connects the
final 10 existing job functions (no new parser, no copied code, zero
new dependencies): xspf-to-csv, xmp-to-csv, fb2-to-csv, osm-to-csv,
tmx-to-csv, dae-to-csv, gltf-to-csv, obj-to-csv, stl-to-csv,
ply-to-csv. Catalog now: total 71 (dxf-to-csv added by wiring74 during
this batch), api_connected 70, api_pending 1 (dxf-to-csv),
frontend_connected 0. Next4/next5/next6 guards' xspf still-pending
example flipped to connected (no pending example remains); api1
guard's pending-501 check now runs only when pending exists, unknown
job still honest 404.

SBOM `--check` was clean as-is at batch start (1080/317); after
rebase, patrol takeover29's uniseg addition had drifted it again,
so this batch truly regenerated it (1081 components, pinned 318,
`--check` rc0). Sparse tree initially
missed tests/requirements/root *.py/scripts; patterns completed and
checks re-run honestly, not skipped (archive-zip neighbour failure
was sparse-missing error_types.py, green after completion).

Guard `tests/test_closure_next7_guard.py` red 3 -> green 3, true
runs in isolated temp dirs (xspf/obj/gltf/ply Chinese fixtures,
titles/paths/generator/comments never leaking); neighbours next6 +
next5 + next4 + next3 + next2 + sbom1 + api1 guards 24 passed total
(--noconftest, CI terminal unverified). Blind draw seed20261229
picked csv-to-json (already connected) and dae-to-csv from the new
batch; fb2-to-csv blind true-run ok, book title/body not leaking.
Ruff F,E9 clean.

Half-finished labelled: merged local only, not pushed public, CI
unverified, frontend entry still 0, Hughes still cannot click --
not repayment. Old four still owed. API pending is now only dxf-to-csv (added mid-batch);
the remaining closure step is the frontend entry (workbench-ui
singleton, beauty line) plus real backend cutover.
