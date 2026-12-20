"""后端 D 分片 B：删除证明 + 成本异常。

删除回执入审计单账本（哈希链）、残留全 0 才宣称不可恢复、
Space/主体绑定验证 fail-closed；成本突增走 descriptive-stats
成熟核心判定，未知价不作 0，样本不足如实分档，自动暂停经
ops 单账本。
"""
from __future__ import annotations

import statistics

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import ops_console as ops
from src.ai.cost_anomaly import scan_and_pause, scan_cost_anomaly
from src.ai.ops_console import OpsStateStore
from src.reliability.deletion_proof import (
    deletion_proof_status,
    issue_deletion_proof,
    verify_deletion_proof,
)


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


def test_proof_residual_zero_claims_irrecoverable_and_verifies():
    store, log = _fake_audit()
    proof = issue_deletion_proof(
        source="account_erasure", actor="alice", principal="alice",
        space_id="space-1", counts={"memories": 3},
        retained={"audit_events": "kept"},
        residual={"memories": 0}, audit_log=log)
    assert proof["tier"] == "residual_zero"
    assert proof["irrecoverable_claim"] is True
    result = verify_deletion_proof(
        proof, expected_space_id="space-1", expected_principal="alice",
        audit_get=store.get)
    assert result["ok"] is True and result["reasons"] == []


def test_proof_residual_present_or_unknown_never_claims():
    store, log = _fake_audit()
    present = issue_deletion_proof(
        source="account_erasure", actor="alice", principal="alice",
        counts={"memories": 3}, residual={"memories": 1}, audit_log=log)
    assert present["tier"] == "residual_present"
    assert present["irrecoverable_claim"] is False
    unknown = issue_deletion_proof(
        source="retention_daily", actor="system",
        counts={"conversation.messages": 5}, residual=None, audit_log=log)
    assert unknown["tier"] == "residual_unknown"
    assert unknown["irrecoverable_claim"] is False


def test_proof_tamper_and_space_mismatch_fail_closed():
    store, log = _fake_audit()
    proof = issue_deletion_proof(
        source="account_erasure", actor="alice", principal="alice",
        space_id="space-1", counts={"memories": 3},
        residual={"memories": 0}, audit_log=log)
    tampered = dict(proof, counts={"memories": 999})
    result = verify_deletion_proof(tampered, audit_get=store.get)
    assert result["ok"] is False and "digest_mismatch" in result["reasons"]
    result = verify_deletion_proof(
        proof, expected_space_id="space-2", audit_get=store.get)
    assert result["ok"] is False and "space_mismatch" in result["reasons"]
    result = verify_deletion_proof(proof, audit_get=lambda _id: None)
    assert result["ok"] is False
    assert "audit_event_not_found" in result["reasons"]


def test_proof_status_counts_from_audit_ledger():
    store, log = _fake_audit()
    issue_deletion_proof(
        source="account_erasure", actor="alice", counts={"memories": 1},
        residual={"memories": 0}, audit_log=log)
    issue_deletion_proof(
        source="retention_daily", actor="system", counts={"brief.files": 2},
        residual=None, audit_log=log)
    events = list(reversed(list(store.values())))
    status = deletion_proof_status(
        audit_query_fn=lambda reverse, limit: events)
    assert status["proof_count"] == 2
    assert status["tiers"] == {"residual_unknown": 1, "residual_zero": 1}
    assert status["last_tier"] == "residual_unknown"


def _rows(bot, daily_costs, start_day=1):
    return [
        {"actor": bot, "created_at": f"2026-12-{start_day + i:02d}T00:00:00",
         "cost": cost}
        for i, cost in enumerate(daily_costs)
    ]


def _outliers(values, threshold=2.0):
    if len(values) < 2:
        return []
    mean = statistics.fmean(values)
    std = statistics.stdev(values)
    if std == 0:
        return []
    return [i for i, v in enumerate(values)
            if abs((v - mean) / std) > threshold]


def _summary(values):
    return {"count": float(len(values)),
            "mean": statistics.fmean(values),
            "median": statistics.median(values),
            "std": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values), "max": max(values), "sum": sum(values)}


def test_cost_spike_detected_unknown_price_never_zero():
    rows = _rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0])
    rows += _rows("bot-b", [2.0, 2.1, 1.9, 2.0, 2.05, 2.0, 2.1])
    rows.append({"actor": "bot-a", "created_at": "2026-12-07T01:00:00",
                 "cost": None})
    report = scan_cost_anomaly(
        rows, outlier_fn=_outliers, summary_fn=_summary)
    assert [a["bot_id"] for a in report["anomalies"]] == ["bot-a"]
    assert report["unknown_price_rows"] == 1
    assert report["tier"] == "degraded"
    bot_a = [b for b in report["bots"] if b["bot_id"] == "bot-a"][0]
    # 未知价行未作 0 计入日花费：末日仍为 40.0
    assert bot_a["last_day_cost"] == 40.0


def test_cost_insufficient_and_all_unknown_honest_tiers():
    report = scan_cost_anomaly(
        _rows("bot-a", [1.0, 50.0]),
        outlier_fn=_outliers, summary_fn=_summary)
    assert report["anomalies"] == []
    assert report["bots"][0]["tier"] == "insufficient_data"
    report = scan_cost_anomaly(
        [{"actor": "bot-a", "created_at": "2026-12-01T00:00:00",
          "cost": None}],
        outlier_fn=_outliers, summary_fn=_summary)
    assert report["tier"] == "not_configured"
    assert report["counts"]["known_price_rows"] == 0


def test_scan_and_pause_uses_ops_single_ledger(tmp_path, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    store = OpsStateStore(tmp_path / "ops.json")
    rows = _rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0])
    report = scan_and_pause(
        rows, actor="owner", store=store,
        outlier_fn=_outliers, summary_fn=_summary)
    assert report["actions"][0]["bot_id"] == "bot-a"
    assert report["actions"][0]["paused"] is True
    assert store.is_paused("bot-a") is True


def test_ops_endpoints_owner_gated(tmp_path, monkeypatch):
    from src.gateway.ops_console import build_router

    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    store = OpsStateStore(tmp_path / "ops.json")
    monkeypatch.setattr(
        ops, "_default_usage_rows",
        lambda: _rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0]))
    monkeypatch.setattr(
        "src.common.descriptive_stats.zscore_outlier_indices", _outliers)
    monkeypatch.setattr(
        "src.common.descriptive_stats.descriptive_summary", _summary)

    from src.gateway.ai_management import GoalViewer

    viewer = GoalViewer(principal="root", subtree=("root",), is_root=True)
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer,
                                    store=store))
    client = TestClient(app, raise_server_exceptions=False)
    scan = client.get("/v1/ops/cost-anomaly")
    assert scan.status_code == 200, scan.text
    assert [a["bot_id"] for a in scan.json()["anomalies"]] == ["bot-a"]
    paused = client.post("/v1/ops/cost-anomaly/scan-and-pause")
    assert paused.status_code == 200, paused.text
    assert store.is_paused("bot-a") is True
    bad = client.post("/v1/ops/deletion-proof/verify", json={})
    assert bad.status_code == 400
