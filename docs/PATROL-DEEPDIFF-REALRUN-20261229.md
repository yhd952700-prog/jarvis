# Patrol deepdiff real-run 2026-12-29 (line 6 takeover10)

- Library layer true connection, judgement 0; daily entry not wired, not repayment.
- deepdiff 9.3.0, MIT, LICENSE original read from wheel dist-info
  (Copyright (c) 2014 - 2026 Sep Dehpour (Seperman) and contributors).
  Direction check: no deepdiff dep/exit and no nested-data diff
  authority in pyproject/NOTICE/src/common before; no dual authority.
- Single exit `src/common/data_diff.py` (diff_values / values_equal,
  fail-closed None, result normalised to plain dict/list/scalar)
  + pyproject direct dep + NOTICE.md.
- Real run isolated venv: values_changed a 1->2 / name old->new,
  dictionary_item_added/removed, equal {} ; SetOrdered and type
  objects normalised after first guard run caught repr leakage.
- Guard red (module missing collection) -> green 3 passed
  `--noconftest` labelled, CI terminal governs; ruff F,E9 clean;
  blind draw seed20261229 50 random structures ok. Pint neighbour
  not in tools-venv, honestly not run.
- Unverified: CI terminal, full conftest, Windows, Hughes visual, daily
  entry. Lock/SBOM regen owed merge coordinator.
- Mockery: structural diff existed since 2014, Jarvis wires it today,
  library layer only; old four (CI red / real backend / Windows /
  formal package+Release zero) all owed. Trade is just one job.
  Promise daily entry with real backend/workbench, est 2026-12-31 to
  2027-01-02, not repayment.
