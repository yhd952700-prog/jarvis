# DEPENDENCY-CHECK-B 2026-12-27

Scope: dependency residual (skill dependency verdict
backfill at the three callers normalize / check /
dependents). Adapter envelope (dependency-check), probe
verdict (probe-check-b), TS judgement core not redone.
Stock bad rows not rewritten/deleted (Hughes approved
deletion with backup+list in a CI-green round; this line
deleted no data).

Defects (probe first, fake judge, temp dir only): unknown
outcome or missing keep/rows/indices silently dropped
declared dependencies; truncated check rows read as no
problem (missing dependency installs); problem=0 hid a
missing row; empty dependents allowed uninstalling a
depended-on skill; keep/indices -1 wrapped to the last
entry, duplicates repeated; container invalid code echoed
its secret; non-mapping verdict crashed; replay ref -1
wrapped/crashed. Also the generic params cleaner dropped
exact-int ``id_token`` as a secret pair, silently breaking
the TS exclude judgement (excluded record found again; the
caller probe masked it).

Fix: sole authority src/common/dependency_value.py gains
normalize/check/dependents verdict_or_none (exact TS shapes
consistent with staged facts: keep = first-occurrence set,
rows status/note/problem/found vs constraint/version facts
and last-record-wins, indices = exact matched set, replay
ref must be a staged ref); callers fail closed with a
neutral contract error. Exact-int id_token fact restored
after params cleaning (string form still dropped); a facts
list truncated by the cleaner bound fails closed.

Guards: tests/test_dependency_check_b_20261227.py red 26 ->
green 30. Regression guard+dependency-check+probe two
batches 44 passed (--noconftest high-load label, terminal
by CI); legit resident-TS normalize/check/dependents paths
(incl. exclude) verified by probe; full-conftest dual
regression OOM-killed under load, honestly unverified.
Ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account.
