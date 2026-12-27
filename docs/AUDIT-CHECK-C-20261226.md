# Audit check c (2026-12-26)
Residual after audit-check-b: kernel AuditEvent direct construction accepted garbage (banana event_type/scope, container principal, string details, NaN timestamp, empty id, unknown hash_alg) crashing to_dict / riding into hash chain; details aliased caller dict; get_audit_write_health(now=garbage) crashed.
Fix: AuditEvent.__post_init__ delegates src/common/audit_value (enum/token/details sole authority), enum strings normalize, details deep-copied, finite timestamp, known hash_alg; health bad now falls back to wall clock.
Guard tests/test_audit_check_c_20261226.py red14->green14; +audit-check-b 21 passed (--noconftest, CI final).
Unverified: CI terminal, full conftest, resident old tree.
