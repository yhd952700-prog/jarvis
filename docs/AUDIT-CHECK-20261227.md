# Audit check 20261227
Residual: workflow approval-audit reconciliation facts (audit a/b/c, chain, trail, ai/automation/gateway/metrics already judged, not redone). Probes first.
Defects: approval/event facts garbage (container run_id/decided_by/seq/hash/correlation/decision with secret, list status, inf decided_at, NaN timestamp) rode verbatim into TS core; coverage exception text (secret) rode into payload; garbage verdict (str counts/gaps, list chain) read as report; garbage/empty data_dir crashed or wrote relative.
Fix: judgement extended sole authority src/common/audit_value (judged_seq/epoch, status/decision vocab, judged_coverage, verdict_ok, report_dir_or_none); garbage reads None/rejected, error type-name only, valid facts preserved.
Guard tests/test_audit_check_20261227.py red4->green5; regression audit b/c + reconciliation 21 passed, 7 fixture errors --noconftest env (CI final); ruff F,E9 clean.
Unverified: CI terminal, full conftest, resident old tree, Windows.
