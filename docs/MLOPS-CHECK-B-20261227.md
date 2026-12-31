# MLOPS-CHECK-B 20261227

Scope: mlops residual terminal/exact/secret/unbounded shapes in
`src/mlops/model_registry_mlops.py`, `experiment_tracker.py`, and
`feature_store.py`. Mlops-check 20261226, experiment-check-b, and
monitor/latency judged surfaces not redone. Probe first (temp
directory only), defects reproduced before fixing. Shape judgement
stays in the sole authority `src/common/mlops_value.py` (new
`text_ok` / `embedding_ok` / `clean_equal`); enum state is read by
identity through `enum_or`, never `==` hooks.

## True defects fixed

1. **Approval revival / wrong approver**: a rejected request could
   be approved (and vice versa, and reviewed back to reviewing) by
   anyone; a second pending card could flip the first decision; a
   fresh request reset a terminal version to pending. Terminal
   requests (approved/rejected/revoked) never revive, only the
   assigned approver may review/decide, duplicate pending requests
   return the existing card, and terminal versions refuse new
   requests. Comments are exact-list and capped.
2. **Stage uniqueness / archived revival / rollback target**: two
   versions could both sit in production, archived versions could
   be promoted back to production, and rollback picked the newest
   non-archived version (a never-promoted development build).
   Production/staging are unique per model (superseded holder
   demotes, recorded), archived is terminal, same-stage is a
   no-op, and rollback prefers the most recent previous
   production version, else the newest registered before the
   current one; rejected versions are never rollback targets.
3. **Registry tampered rows / deep lineage**: evil-eq status/stage
   faked `is_approved`/`is_production`, a tampered container
   `version_id` crashed/echoed in compare, junk rows crashed
   stats, and a 3000-deep lineage chain RecursionErrored. Exact
   enum identity, exact-row reads/counts, judged ids in compare,
   iterative node-capped lineage tree.
4. **Run terminal revival**: finished runs accepted late
   metric/param/artifact logging and re-ending flipped
   completed->failed; `end_run(status=RUNNING)` was accepted;
   evil-eq status faked running/finished; deleting an experiment
   left orphan runs and a dangling active id. Finished runs are
   terminal (logging no-ops, artifacts refuse, re-end returns the
   run unchanged), end status must be terminal, child/parent runs
   must be running, delete cascades by experiment id and clears
   the active run, stats count exact rows only.
5. **Feature type validation**: TEXT/EMBEDDING/LIST/MAP/DATETIME
   (and media) values validated anything, including secret dicts
   and NaN. Each type now judges exact shape: secret/bidi-free
   text, finite bounded embedding (shape-checked), list/map that
   survive bounded cleaning unchanged, parseable ISO datetime,
   judged media reference, exact bool, judged categorical.
6. **Feature store tampered/unbounded**: duplicate registration
   silently retyped a live feature, subclass definitions with
   property hooks registered, junk rows listed/counted, offline
   writes ignored the cache bound and iterated unbounded input,
   tampered cached secret values served offline (expiry ignored),
   and deep lineage graphs recursed. Duplicate registration keeps
   the original definition, exact-type definitions/rows/views/
   lineage, offline write exact/bounded with eviction, offline
   reads exact/valid/unexpired/judged, iterative node-capped
   lineage graph, exact stats.

## Verification

Guard `tests/test_mlops_check_b_20261227.py` red 6 -> green 6.
Narrow regression and ruff/premerge results are recorded in
`JOURNAL-mlops-check-b-20261227.md` (`--noconftest` under load
labelled there; CI terminal is the final word). Tests zero
deletions.

Residual: stored bad rows are judged/skipped on read, not
rewritten or deleted (Hughes deletion batch needs backup + list +
CI-green round). Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real accounts/models.
