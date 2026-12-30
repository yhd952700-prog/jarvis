# Closure next23 (2026-12-29)

Half-finished inventory repayment batch, line 5 division. API-connected
is NOT frontend-clickable and NOT repayment: merged locally only, not
pushed public, CI terminal unverified, frontend entry still 0, Hughes
cannot click it yet. Judgement layer: 0 pieces.

## Inventory measured

- real-jobs catalog 90/90, api_pending 0, frontend_connected 0.
- text-tools catalog 13/13, frontend_connected 0.
- SBOM `--check` red: committed SBOM drifted from requirements
  (patrol libraries pinned since next22 without same-batch regen).

## Truly closed this batch

- Text-tools batch 5, reusing existing `src.common` single exits,
  zero new dependencies:
  - natural-sort — natsort 8.4.0, MIT (`natural_sort.natural_sorted`);
    names from text lines or options.items, garbage/empty 400.
  - safe-filename — pathvalidate 3.3.1, MIT
    (`filename_sanitize.safe_filename`); CON.txt -> CON_.txt,
    unusable names 400.
  - duration-parse — pytimeparse2 1.7.1, MIT
    (`duration_parse.parse_duration_seconds`); 1h30m -> 5400,
    garbage 400.
  Text-tools catalog 16/16, api_pending 0, frontend_connected 0
  honest False.
- next19/next20/next22 guard catalog counts updated 13 -> 16 in the
  same batch (配套).
- SBOM truly regenerated with the existing CycloneDX tool:
  1092 -> 1095 components / pinned 332 (rebase chase: patrol47 fontTools drift regenerated in the same batch), matching requirements
  exactly.

## Evidence

- Guard first red 3, then green 4 (`--noconftest` labelled, CI
  terminal is the verdict): catalog honesty, batch-5 real runs
  (file2 before file10, Chinese names natural order, CON_.txt,
  报告202612.md, 1h30m=5400, 2 days=172800, bad input 400,
  unknown 404), blind draw seed20261229, real-jobs catalog still
  complete. The three libraries were truly installed pinned into an
  isolated target (natsort 8.4.0 / pathvalidate 3.3.1 /
  pytimeparse2 1.7.1) and run.
- SBOM regeneration rc0 with exact-match verification printed by
  the tool. Ruff F,E9 clean (see journal).

## Still owed

Remaining patrol libraries still have no daily entry; frontend entry
0 for real-jobs and text-tools; public sync + CI green (ci-watch
singleton); real backend cutover; Windows real machine; Hughes
visual check; full conftest. Old four all owed.
