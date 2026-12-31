# Closure next9 — connect iges API (2026-12-29)

Half-finished honesty: API connected != frontend clickable != repayment.
Frontend entry UI is workbench-ui singleton (beauty line); frontend_connected
stays honestly False/0 until Hughes can click it. Unpushed/CI unverified = owed.

- Inventory: catalog 73, api_connected 72, pending 1 (iges-to-csv, wiring77
  left it pending), frontend 0. SBOM `--check` clean 1081/318 at batch start; rebase found patrol
  takeover30 py3langid without same-batch SBOM regen (recurrence), truly
  regenerated 1082 components / pinned 319 in this batch.
- True closure: `_run_iges_to_csv` reuses existing
  `src.documents.iges_job.export_iges_csv` (stdlib PSF counts, zero new
  dependency, no parser self-built). Catalog now 73/73, pending 0, frontend 0;
  iges carries the next8 `frontend_entry` contract for the beauty panel.
- Evidence: guard `tests/test_closure_next9_guard.py` red 3 (501 pending)
  -> green 3; neighbours next8+next7+api1 total 15 passed
  (`--noconftest` labelled, CI terminal unverified); ruff F,E9 clean;
  blind draw seed20261229 csv-to-json true-run 200 converted=1;
  Chinese iges fixture converted=1 failed=1, SECRET values never exported,
  out-in-src 400, unknown 404.
- Owed: public sync (ci-watch singleton), CI terminal, frontend panel,
  real-backend cutover, Windows real machine, Hughes visual. Old four owed.
