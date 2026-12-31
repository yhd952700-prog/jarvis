"""Legal-hold check guards (20261226): hold must never silently not protect."""
import time

import pytest

from src.kernels.retention.legal_hold import LegalHold, LegalHoldRegistry
from src.security.audit_trail import (
    AuditTrailEventType,
    AuditRetentionPolicy,
    AuditSeverity,
    AuditTrailManager,
)


def test_global_scope_case_variants_protect_everything():
    for scope in ("GLOBAL", "Global", " global "):
        reg = LegalHoldRegistry()
        reg.place("litigation", "counsel", scope=scope)
        assert reg.is_held("rec-1"), scope


def test_empty_reason_or_placed_by_and_expired_at_placement_refused():
    reg = LegalHoldRegistry()
    with pytest.raises(ValueError):
        reg.place("", "counsel")
    with pytest.raises(ValueError):
        reg.place("litigation", "   ")
    with pytest.raises(ValueError):
        LegalHold("h1", "r", "y", placed_at=2000.0, expires_at=1000.0)
    with pytest.raises(ValueError):
        LegalHold("h1", "r", "y", placed_at=2000.0, expires_at=2000.0)


def test_audit_policy_legal_hold_actually_blocks_apply_retention():
    mgr = AuditTrailManager(retention_policy=AuditRetentionPolicy(
        name="hold", retention_days=0, legal_hold=True))
    mgr.log_event(AuditTrailEventType.LOGIN, AuditSeverity.LOW, actor_id="a")
    mgr._store._event_list[0].timestamp = time.time() - 10 * 86400
    assert mgr.apply_retention() == 0
    assert mgr.count_events() == 1
    # A second, non-hold policy does not lift the hold.
    mgr.add_retention_policy(AuditRetentionPolicy(
        name="short", retention_days=0))
    assert mgr.apply_retention() == 0
    assert mgr.count_events() == 1


def test_audit_policy_shape_judged_and_garbage_policy_refused():
    with pytest.raises(ValueError):
        AuditRetentionPolicy(name="x", retention_days=-1)
    with pytest.raises(ValueError):
        AuditRetentionPolicy(name="x", retention_days=30, legal_hold="false")
    with pytest.raises(ValueError):
        AuditRetentionPolicy(name="x", retention_days=True)
    with pytest.raises(ValueError):
        AuditRetentionPolicy(name=" ", retention_days=30)
    with pytest.raises(ValueError):
        AuditRetentionPolicy(name="x", retention_days=30,
                             min_severity="bogus")
    with pytest.raises(ValueError):
        AuditRetentionPolicy(name="x", retention_days=30,
                             archive_after_days=-3)
    mgr = AuditTrailManager()
    with pytest.raises(ValueError):
        mgr.add_retention_policy("garbage")
    with pytest.raises(ValueError):
        AuditTrailManager(retention_policy="garbage")
    # Mutated-after-construction garbage fails closed at apply time.
    mgr.log_event(AuditTrailEventType.LOGIN, AuditSeverity.LOW)
    mgr._retention_policies[0].retention_days = -365
    assert mgr.apply_retention() == 0
    assert mgr.count_events() == 1
