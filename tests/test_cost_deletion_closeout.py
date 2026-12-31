"""成本异常/删除证明完整性收口（2026-12-24 探查实证后修复）。

红证（修复前实测）：5 天 1000 倍突增判 normal/ready；坏账行整扫
抛错、负数掩盖突增、无归属花费消失；空/负/分数残留宣称不可
恢复；篡改回执验证失败仍带 claim；空审计哈希验证通过；回执
计数只扫最新 200 条任意审计事件。
"""
from __future__ import annotations

import os
import shutil

import pytest

from src.ai.cost_anomaly import MIN_DAYS, scan_cost_anomaly
from src.reliability.deletion_proof import (
    deletion_proof_status,
    issue_deletion_proof,
    verify_deletion_proof,
)


@pytest.fixture
def ts_cores(monkeypatch):
    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    import src.dual_engine.cost_anomaly as ca
    import src.dual_engine.deletion_proof as dp

    monkeypatch.setattr(ca, "default_client", lambda: ca.oneshot_client())
    monkeypatch.setattr(dp, "default_client", lambda: dp.oneshot_client())


def _rows(bot, costs):
    return [
        {"actor": bot, "created_at": f"2026-12-{i + 1:02d}T00:00:00",
         "cost": cost}
        for i, cost in enumerate(costs)
    ]


def test_min_days_domain_can_actually_flag(ts_cores):
    # n=5 sample-z cap (n-1)/sqrt(n)=1.79 < 2.0: judgement was
    # vacuous and read ready. Now short series is honest
    # insufficient_data; MIN_DAYS series can flag.
    assert MIN_DAYS == 7
    short = scan_cost_anomaly(_rows("bot-a", [1, 1, 1, 1, 1000]))
    assert short["bots"][0]["tier"] == "insufficient_data"
    assert short["tier"] == "degraded"
    full = scan_cost_anomaly(_rows("bot-a", [1, 1, 1, 1, 1, 1, 1000]))
    assert [a["bot_id"] for a in full["anomalies"]] == ["bot-a"]


def test_corrupt_cost_rows_unknown_never_zero_never_crash(ts_cores):
    base = _rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0])
    for bad in ("abc", float("nan"), float("inf"), -50.0, True):
        rows = base + [{"actor": "bot-a",
                        "created_at": "2026-12-07T01:00:00", "cost": bad}]
        report = scan_cost_anomaly(rows)
        # Spike still detected; corrupt row counted unknown,
        # never offsetting (negative) or adding (bool) spend.
        assert [a["bot_id"] for a in report["anomalies"]] == ["bot-a"], bad
        assert report["unknown_price_rows"] == 1, bad
        assert report["bots"][0]["last_day_cost"] == 40.0, bad


def test_unattributed_spend_counted_not_vanished(ts_cores):
    rows = _rows("bot-a", [1.0] * 7) + [
        {"actor": "", "created_at": "2026-12-07T01:00:00", "cost": 999.0},
        {"actor": "bot-a", "created_at": "", "cost": 999.0},
    ]
    report = scan_cost_anomaly(rows)
    assert report["unattributed_rows"] == 2
    assert report["unknown_price_rows"] == 2
    assert report["tier"] == "degraded"


def test_truncated_window_never_ready(ts_cores):
    report = scan_cost_anomaly(
        _rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 1.02]),
        rows_truncated=True)
    assert report["tier"] == "degraded"
    assert report["rows_truncated"] is True


def test_cost_rows_fetcher_pages_full_window(monkeypatch):
    import src.gateway.account_usage as usage
    from src.ai import ops_console as ops

    all_rows = [{"actor": "bot-a", "created_at": "2026-12-01T00:00:00",
                 "cost": 1.0} for _ in range(450)]
    calls = []

    def fake_usage_events(principal, **kw):
        calls.append(kw)
        start = kw["offset"]
        return {"events": all_rows[start:start + kw["limit"]]}

    monkeypatch.setattr(usage, "usage_events", fake_usage_events)
    rows, truncated = ops._cost_anomaly_usage_rows()
    assert len(rows) == 450
    assert truncated is False
    assert [c["offset"] for c in calls] == [0, 200, 400]
    assert all(c["since"] for c in calls)

    rows, truncated = ops._cost_anomaly_usage_rows(cap=300)
    assert len(rows) == 300
    assert truncated is True


class _Event:
    def __init__(self, event_id, event_hash):
        self.event_id = event_id
        self.event_hash = event_hash


def _fake_audit():
    store = {}

    def log(event_type, principal, scope, outcome, details=None,
            correlation_id=None):
        event = _Event(f"ev-{len(store) + 1}", f"hash-{len(store) + 1}")
        store[event.event_id] = {
            "event_id": event.event_id,
            "event_hash": event.event_hash,
            "details": dict(details or {}),
        }
        return event

    return store, log


def test_empty_or_corrupt_residual_never_claims(ts_cores):
    _store, log = _fake_audit()
    empty = issue_deletion_proof(
        source="account_erasure", actor="alice",
        counts={"memories": 3}, residual={}, audit_log=log)
    assert empty["tier"] == "residual_unknown"
    assert empty["irrecoverable_claim"] is False
    for bad in ({"memories": -1}, {"memories": 0.9}, {"memories": True}):
        with pytest.raises(ValueError, match="non-negative int"):
            issue_deletion_proof(
                source="account_erasure", actor="alice",
                counts={"memories": 3}, residual=bad, audit_log=log)
    with pytest.raises(ValueError, match="non-negative int"):
        issue_deletion_proof(
            source="account_erasure", actor="alice",
            counts={"memories": -3}, residual={"memories": 0},
            audit_log=log)


def test_failed_verify_never_carries_claim_and_hash_required(ts_cores):
    store, log = _fake_audit()
    proof = issue_deletion_proof(
        source="account_erasure", actor="alice", principal="alice",
        space_id="space-1", counts={"memories": 3},
        residual={"memories": 0}, audit_log=log)
    ok = verify_deletion_proof(proof, audit_get=store.get)
    assert ok["ok"] is True
    assert ok["irrecoverable_claim"] is True
    tampered = verify_deletion_proof(
        dict(proof, counts={"memories": 999}), audit_get=store.get)
    assert tampered["ok"] is False
    assert tampered["irrecoverable_claim"] is False
    # Replay with the audit hash stripped no longer verifies.
    stripped = verify_deletion_proof(
        dict(proof, audit_event_hash=""), audit_get=store.get)
    assert stripped["ok"] is False
    assert "audit_event_hash_mismatch" in stripped["reasons"]
    assert stripped["irrecoverable_claim"] is False
    # Cross-space replay still refused when binding expected.
    replay = verify_deletion_proof(
        proof, expected_space_id="space-2", audit_get=store.get)
    assert replay["ok"] is False
    assert replay["irrecoverable_claim"] is False


def test_status_true_total_not_window(ts_cores):
    events = [{"details": {"action": "data.deletion_proof",
                           "tier": "residual_zero"}}]
    status = deletion_proof_status(
        audit_query_fn=lambda reverse, limit: events,
        audit_count_fn=lambda details_action: 42)
    assert status["proof_count"] == 42
    assert status["last_tier"] == "residual_zero"
    assert status["scanned_events"] == 1


def test_audit_details_action_filter_real_ledger(tmp_path):
    from src.kernels.audit import AuditEventType, AuditScope, AuditStore

    store = AuditStore(db_path=str(tmp_path / "audit.db"))
    for i in range(3):
        store.log_event(
            AuditEventType.STATE_CHANGE, "alice", AuditScope.L3, "allow",
            details={"action": "data.deletion_proof",
                     "tier": "residual_zero", "proof_id": f"p{i}"})
    for _ in range(5):
        store.log_event(
            AuditEventType.STATE_CHANGE, "bob", AuditScope.L3, "allow",
            details={"action": "other.thing"})
    assert store.count_events(
        details_action="data.deletion_proof") == 3
    events = store.query_events(
        reverse=True, limit=2, details_action="data.deletion_proof")
    assert [e["details"]["proof_id"] for e in events] == ["p2", "p1"]
    assert store.count_events() == 8
