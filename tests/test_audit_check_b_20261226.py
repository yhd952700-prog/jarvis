"""Audit-check-b guards (2026-12-26).

Registration: docs/AUDIT-CHECK-B-20261226.md
Probes first: duplicate ids rewrote history, corrupt store read
empty then overwrote, ``success="false"`` read success, hash
canonical forms excluded actor/ip/resource fields (tamper still
verified), NaN cleanup deleted everything, empty-string filters
matched everything, export leaked cookie/otp/dsn/x-api-key.
"""
import json

import pytest

from src.audit.export import export_jsonl
from src.audit.models import AuditLogEvent, auth_event
from src.audit.store import LegacyJsonAuditStore
from src.security.audit_logger import CryptoAuditLogger, CryptoOperation
from src.security.audit_policy import AuditPolicyEventType as PolicyType
from src.security.audit_policy import AuditKernel
from src.security.audit_trail import (
    AuditTrailEvent as TrailEvent,
    AuditTrailEventType,
    AuditSeverity,
    HashChainAuditor,
    InMemoryAuditStore,
)


def _legacy(eid="evt-1", **kw):
    return AuditLogEvent(eid, "authentication", 1000.0, "src", **kw)


def test_legacy_event_shape_and_success_flag():
    with pytest.raises(ValueError):
        auth_event("authentication", "u1", success="false")
    assert auth_event("authentication", "u1", success=False).status == "failure"
    for bad in (
        lambda: AuditLogEvent(["x"], "t", 1.0, "src"),
        lambda: AuditLogEvent("e", "t\nforged", 1.0, "src"),
        lambda: AuditLogEvent("e", "t", float("nan"), "src"),
        lambda: AuditLogEvent("e", "t", "soon", "src"),
        lambda: AuditLogEvent("e", "t", 1.0, "src", severity="bogus"),
        lambda: AuditLogEvent("e", "t", 1.0, "src", status="ok"),
        lambda: AuditLogEvent("e", "t", 1.0, "src", details=["a"]),
        lambda: AuditLogEvent.from_dict(["x"]),
        lambda: AuditLogEvent.from_dict({"event_id": "e", "details": ["a"]}),
    ):
        with pytest.raises(ValueError):
            bad()
    ev = _legacy(details={"k": [1, 2]})
    ev.details["k"].append(3)
    assert _legacy(details={"k": [1, 2]}).details == {"k": [1, 2]}


def test_legacy_store_duplicate_corrupt_and_filters(tmp_path):
    path = tmp_path / "events.json"
    store = LegacyJsonAuditStore(str(path))
    store.emit(_legacy(status="failure", message="original"))
    with pytest.raises(ValueError):
        store.emit(_legacy(status="success", message="rewritten"))
    assert store.get("evt-1").message == "original"
    assert store.get(["evt-1"]) is None
    assert len(store.list({"start_time": 0, "end_time": 2000})) == 1
    assert len(store.list({"start_time": 2000})) == 0
    with pytest.raises(ValueError):
        store.list({"no_such": None})
    with pytest.raises(ValueError):
        store.list("status")
    with pytest.raises(ValueError):
        store.filter_by_time_range("0", "2000")
    assert store.filter_by_status(["failure"]) == []
    # Corrupt existing file: fail closed, never read empty and
    # overwrite the prior audit file on the next emit.
    path.write_text("{corrupt", encoding="utf-8")
    with pytest.raises(ValueError):
        LegacyJsonAuditStore(str(path))
    assert path.read_text(encoding="utf-8") == "{corrupt"


def test_export_redacts_credential_fields_and_quoted_secrets():
    out = export_jsonl([{
        "event_id": "e1",
        "cookie": "session=xyzvalue",
        "otp": "123456",
        "pin": "9999",
        "dsn": "postgres://u:p@h/db",
        "x-api-key": "abcdefghijklmnop",
        "authorization": "Bearer abcdefghijklmnop",
        "note": "quoted sk-1234567890abcdefghij here",
        "monkey": "banana",
        "long": "x" * 600,
    }])
    row = json.loads(out)
    for key in ("cookie", "otp", "pin", "dsn", "x-api-key", "authorization"):
        assert "xyzvalue" not in str(row[key])
        assert row[key] in ("[redacted]", "[REDACTED]")
    assert "sk-1234567890" not in row["note"]
    assert row["monkey"] == "banana"
    assert row["long"] == "x" * 600  # export does not truncate evidence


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


def test_policy_kernel_log_and_query_shape():
    kernel = AuditKernel(hwm_path="")
    entry = kernel.log(PolicyType.RBAC_CHECK, "alice", result="deny")
    assert kernel.query(filter_principal="") == []
    assert kernel.query(event_types=[]) == []
    assert len(kernel.query(filter_principal="alice")) == 1
    for bad in (
        lambda: kernel.log("bogus_type", "alice"),
        lambda: kernel.log(PolicyType.RBAC_CHECK, ["alice"]),
        lambda: kernel.log(PolicyType.RBAC_CHECK, "alice", scope=["L7"]),
        lambda: kernel.log(PolicyType.RBAC_CHECK, "alice", metadata=["x"]),
        lambda: kernel.query(filter_since="yesterday"),
        lambda: kernel.query(event_types="rbac_check"),
    ):
        with pytest.raises(ValueError):
            bad()
    assert len(kernel.query()) == 1  # refused logs appended nothing
    assert kernel.verify_integrity() == (True, None)
    assert entry.event_type is PolicyType.RBAC_CHECK
    # String event type from a stored/legacy caller normalizes.
    kernel.log("rbac_check", "bob", result="allow")
    assert kernel.stats()["by_event_type"] == {"rbac_check": 2}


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
