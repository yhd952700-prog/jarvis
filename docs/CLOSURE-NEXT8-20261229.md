# Closure next8 — last pending connected + frontend entry contract (2026-12-29)

Half-finished stock: catalog 71 real jobs, 70 API-connected, 1 honest
501 (dxf-to-csv, added mid-batch by wiring74), frontend entry still 0.
This batch truly connects dxf-to-csv reusing the existing
`src.documents.dxf_job.export_dxf_csv` (stdlib PSF group-code counts,
zero new dependencies, no copied code): catalog now total 71,
api_connected 71, api_pending 0;
rebase then found wiring76 step-to-csv (catalog 72, pending 1 again),
connected in the same batch: total 72, api_connected 72, api_pending 0, frontend_connected 0.

Frontend entry push (workbench-ui singleton is held by beauty line
b341, this line does not take the interface): every catalog job now
carries a `frontend_entry` contract — `{method: POST, endpoint:
"/v1/real-jobs/run/<id>", fields: ["src","out","options"], src_kind,
out_kind}` — so the beauty line can wire one generic panel for all 72
jobs instead of 71 bespoke forms. `frontend_connected` stays honestly
False/0 until Hughes can click it; a contract is not a click.

Guard `tests/test_closure_next8_guard.py` red 3 -> green 3, then
pending again on step -> green 4 (sparse swallowed the new guard
file on rebase; restored from HEAD and re-run honestly), true runs
in isolated temp dirs (Chinese dxf fixture, layer/text never leaking,
bad file failed not aborting, unknown 404, out-in-src 400);
neighbours next7+next6+next5+next4+next3+api1 guards 23 passed total
(--noconftest, CI terminal unverified). Blind draw seed20261229
picked csv-to-json; blind true-run 200 converted=1. Ruff F,E9 clean.
SBOM `--check` clean as-is at batch start (1081/318), no new library
this batch.

Half-finished labelled: merged local only, not pushed public, CI
unverified, frontend entry still 0 (contract ready, panel owed to
beauty line), Hughes still cannot click -- not repayment. Old four
still owed (CI red, real backend not cut over, Windows unverified,
formal package/Release zero).
