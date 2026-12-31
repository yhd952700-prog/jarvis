# Audit check 20261227
Residual: workflow approval-audit reconciliation facts (audit a/b/c, chain, trail, ai/automation/gateway/metrics already judged, not redone). Probes first.
Defects: approval/event facts garbage (container run_id/decided_by/seq/hash/correlation/decision with secret, list status, inf decided_at, NaN timestamp) rode verbatim into TS core; coverage exception text (secret) rode into payload; garbage verdict (str counts/gaps, list chain) read as report; garbage/empty data_dir crashed or wrote relative.
Fix: judgement extended sole authority src/common/audit_value (judged_seq/epoch, status/decision vocab, judged_coverage, verdict_ok, report_dir_or_none); garbage reads None/rejected, error type-name only, valid facts preserved.
Guard tests/test_audit_check_20261227.py red4->green5; regression audit b/c + reconciliation 21 passed, 7 fixture errors --noconftest env (CI final); ruff F,E9 clean.
Unverified: CI terminal, full conftest, resident old tree, Windows.

## audit-check-c residual
Scope: legacy src.audit models/store/export residual (prior audit a/b/c, chain/trail, reconciliation, separation already judged, not redone). Probes first.
Defects: emit_simple/auth/system/security silently dropped session_id/extra/unknown kwargs (fake success losing fields); filter_by_user(None) matched anonymous events (widened query); mutated event to_dict rode container type/NaN timestamp and get_stats crashed unhashable; from_dict invented event_id/timestamp and ignored unknown keys (tampered row new identity); export allowed duplicate event_ids and propagated to_dict exception secret text; load accepted unbounded hash_chain strings and any hash_alg string, unreadable-store error echoed exception text.
Fix: judgement extended sole authority src/common/audit_value (event_kwargs_or_none/hash_chain_or_none, vocab reuse); kwargs strict with session/extra passthrough, garbage filters match nothing, to_dict/stats re-judge fail-closed, from_dict requires identity fields and known keys only, export duplicate/exc neutral, load bounded chain + known alg.
Guard tests/test_audit_check_c_20261227.py red6->green6; regression audit b/c + audit 20261227 a/b + legalhold 44 passed --noconftest (CI final); ruff F,E9 clean.
Stock bad rows not rewritten/deleted. Unverified: CI terminal, full conftest, resident old tree, Windows, true account.
