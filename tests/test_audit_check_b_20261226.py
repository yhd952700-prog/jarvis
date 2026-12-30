"""Audit-check-b guards (2026-12-26).

Registration: docs/AUDIT-CHECK-B-20261226.md
Probes first: duplicate ids rewrote history, corrupt store read
empty then overwrote, ``success="false"`` read success, hash
canonical forms excluded actor/ip/resource fields (tamper still
verified), NaN cleanup deleted everything, empty-string filters
matched everything, export leaked cookie/otp/dsn/x-api-key.
"""
import pytest

from src.security.audit_logger import CryptoAuditLogger, CryptoOperation
from src.security.audit_trail import (
    AuditTrailEvent as TrailEvent,
    AuditTrailEventType,
    AuditSeverity,
    HashChainAuditor,
    InMemoryAuditStore,
)


def _trail(eid="e1", **kw):
    base = dict(actor_id="alice", actor_type="user", resource="/admin",
                ip_address="1.2.3.4", user_agent="UA", status="success")
    base.update(kw)
    return TrailEvent(eid, AuditTrailEventType.LOGIN, AuditSeverity.LOW,
                      1000.0, **base)


def test_trail_hash_covers_all_fields_and_secret_shape():
    store = InMemoryAuditStore(max_events=10)
    auditor = HashChainAuditor(store)
    event = auditor.record_event(_trail())
    for field, value in (("ip_address", "9.9.9.9"), ("resource", "/etc"),
                         ("actor_type", "system"), ("user_agent", "evil")):
        original = getattr(event, field)
        setattr(event, field, value)
        assert auditor.verify_chain()[0] is False, field
        setattr(event, field, original)
    assert auditor.verify_chain() == (True, 1, [])
    with pytest.raises(ValueError):
        HashChainAuditor(InMemoryAuditStore(), secret_key="abc")
    with pytest.raises(ValueError):
        HashChainAuditor(InMemoryAuditStore(), secret_key=b"")
    with pytest.raises(ValueError):
        TrailEvent("e", "login", AuditSeverity.LOW, 1.0)
    with pytest.raises(ValueError):
        TrailEvent.from_dict({"event_id": "e"})


def test_trail_store_filters_cleanup_duplicate():
    with pytest.raises(ValueError):
        InMemoryAuditStore(max_events="10")
    with pytest.raises(ValueError):
        InMemoryAuditStore(max_events=0)
    store = InMemoryAuditStore(max_events=10)
    auditor = HashChainAuditor(store)
    auditor.record_event(_trail())
    with pytest.raises(ValueError):
        auditor.record_event(_trail(status="failure"))
    assert store.get_event("e1").status == "success"
    assert store.get_event(["e1"]) is None
    assert store.query(actor_id="") == []
    assert store.query(status="") == []
    assert len(store.query(start_time=0)) == 1
    assert store.count(start_time=2000) == 0
    with pytest.raises(ValueError):
        store.query(start_time="0")
    with pytest.raises(ValueError):
        store.cleanup(float("nan"))
    assert len(store.query()) == 1  # NaN cleanup deleted nothing
    with pytest.raises(ValueError):
        store.get_events_in_range(0, float("inf"))
    assert auditor.verify_chain(end_time=0) == (True, 0, [])


def test_crypto_logger_shape_and_limit():
    logger = CryptoAuditLogger(hwm_path="")
    with pytest.raises(ValueError):
        logger.log(CryptoOperation.SIGN, success="false")
    with pytest.raises(ValueError):
        logger.log("sign")
    with pytest.raises(ValueError):
        logger.log(CryptoOperation.SIGN, details=["x"])
    with pytest.raises(ValueError):
        logger.log(CryptoOperation.SIGN, duration_ms=float("nan"))
    assert logger.get_events() == []
    logger.log(CryptoOperation.SIGN, success=False)
    assert logger.get_events(limit=0) == []
    assert len(logger.get_events(limit=1)) == 1
    for bad_limit in ("1", -1, True, 1.5):
        with pytest.raises(ValueError):
            logger.get_events(limit=bad_limit)
    assert logger.verify_chain() is True
