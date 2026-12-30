# Closure next10 — connect off+x3d API (2026-12-29)

Half-finished honesty: API connected != frontend clickable != repayment.
Frontend entry UI is workbench-ui singleton (beauty line); frontend_connected
stays honestly False/0 until Hughes can click it. Unpushed/CI unverified = owed.

- Inventory: catalog 74, api_connected 73, pending 1 (off-to-csv, wiring78
  left it pending), frontend 0. SBOM `--check` clean 1082/319 at batch
  start; rebase found patrol takeover31 emoji library without same-batch
  SBOM regen (recurrence), truly regenerated 1083 components / pinned 320.
- True closure: `_run_off_to_csv`/`_run_x3d_to_csv` reuse existing
  `src.documents.off_job.export_off_csv` (stdlib PSF counts) and
  `src.documents.x3d_job.export_x3d_csv` (existing xml_parse, lxml
  BSD-3-Clause already declared), zero new dependency, no parser
  self-built. Rebase found wiring79 x3d catalog 75 pending 1 again,
  connected same batch. Catalog now 75/75, pending 0, frontend 0;
  off/x3d carry the next8 `frontend_entry` contract for the beauty panel.
- Evidence: guard `tests/test_closure_next10_guard.py` red 3 (501 pending)
  -> green 3; neighbours next9+next8+api1+sbom1 total 17 passed
  (`--noconftest` labelled, CI terminal unverified); ruff F,E9 clean;
  blind draw seed20261229 csv-to-json true-run 200 converted=1;
  Chinese off fixture converted=1 failed=1, SECRET comment never exported,
  out-in-src 400, unknown 404.
- Owed: public sync (ci-watch singleton), CI terminal, frontend panel,
  real-backend cutover, Windows real machine, Hughes visual. Old four owed.
