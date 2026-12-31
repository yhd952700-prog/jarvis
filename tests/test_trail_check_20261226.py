"""Trail-check guards (docs/TRAIL-CHECK-20261226.md)."""
from __future__ import annotations

import json
import logging

import pytest


def test_gateway_projection_redacts_all_credential_forms():
    from src.gateway.audit import _redact, _row_to_event

    out = _redact({
        "otp": "123456", "pin": 9999, "dsn": "postgres://u:p@h/db",
        "x-api-key": "abc", "X-Api-Key": "def", "auth_token": "t",
        "note": "password=hunter2secret", "plain": "hello",
        "nested": [{"cookie": "session=abc"}],
    })
    blob = json.dumps(out)
    for secret in ("123456", "9999", "postgres://u:p", "hunter2secret",
                   "session=abc"):
        assert secret not in blob
    assert out["plain"] == "hello"
    # list details must not bypass projection; top-level action/target
    # are extracted from the redacted projection, never raw details.
    row = (1, "e", "t", "p", "L1", 1.0, "c", "success",
           json.dumps([{"otp": "123456"}]), "h", "ph", "sha", None)
    assert "123456" not in json.dumps(_row_to_event(row))
    row = (1, "e", "t", "p", "L1", 1.0, "c", "success",
           json.dumps({"action": "x", "target": "password=hunter2secret"}),
           "h", "ph", "sha", None)
    event = _row_to_event(row)
    assert "hunter2secret" not in json.dumps(event)
    # garbage shapes read bounded placeholders, never crash / repr
    assert _redact({"v": float("nan"), "big": 10 ** 5000, 1: "a"})


def test_ai_and_state_audit_cannot_forge_or_leak(monkeypatch):
    import src.kernels.audit as ka
    from src.ai.audit import emit
    from src.common.state_audit import state_change_audit

    captured = {}
    monkeypatch.setattr(ka, "log_event", lambda **kw: captured.update(kw))
    assert emit("real.action", module="m", outcome="success",
                layer="forged", password="hunter2secret", otp=123456)
    assert captured["details"]["layer"] == "capability"
    assert "hunter2secret" not in json.dumps(captured["details"])
    assert "123456" not in json.dumps(captured["details"])
    # garbage identity/outcome: no write, honest False
    captured.clear()
    assert emit("a", module="m", outcome="banana\nforged") is False
    assert emit("a", module="m", actor=["evil"]) is False
    assert emit("a", module="m", correlation_id=["x"]) is False
    assert captured == {}

    captured.clear()
    monkeypatch.setattr(
        ka, "get_audit_store",
        lambda: type("S", (), {
            "log_event": lambda self, **kw: captured.update(kw)})())
    state_change_audit("real", "alice", "success",
                       {"action": "forged", "otp": 123456},
                       fallback_principal="sys", log_label="x",
                       logger=logging.getLogger("t"))
    assert captured["details"]["action"] == "real"
    assert "123456" not in json.dumps(captured["details"])
    captured.clear()
    state_change_audit("a", "alice", "success", ["not-a-dict"],
                       fallback_principal="sys", log_label="x",
                       logger=logging.getLogger("t"))
    assert captured == {}


def test_automation_audit_sanitize_and_shape():
    from src.automation.audit import AutomationAudit, _sanitize_param

    cycle = {}
    cycle["self"] = cycle
    with pytest.raises(ValueError):
        _sanitize_param("params", cycle)
    out = _sanitize_param("params", {
        "otp": 123456, "v": float("nan"), "w": float("inf"),
        "big": 10 ** 5000})
    with pytest.raises(ValueError):
        _sanitize_param("params", {("k", 1): "v"})
    blob = json.dumps(out)
    assert "123456" not in blob and "NaN" not in blob

    class FakeStore:
        def log_event(self, **kw):
            self.kw = kw
            return type("E", (), {"event_id": "e1"})()

    store = FakeStore()
    audit = AutomationAudit(store=store)
    audit.record_action(principal="alice", session_id="s", step_no=1,
                        action="click", outcome="success",
                        target="window",
                        params={"otp": 123456})
    blob = json.dumps(store.kw["details"])
    assert "123456" not in blob
    for bad in ({"principal": ["evil"]}, {"step_no": True},
                {"step_no": 1.9}, {"outcome": "banana\nx"},
                {"stage": "banana"}, {"action": ["x"]},
                {"target": "user typed secret text"}):
        kwargs = dict(principal="a", session_id="s", step_no=1,
                      action="x", outcome="success")
        kwargs.update(bad)
        with pytest.raises(Exception):
            audit.record_action(**kwargs)
    from src.automation.audit import AutomationAuditError
    with pytest.raises(AutomationAuditError):
        audit.record_observation(principal="a", observation=object())


def test_authority_redact_and_forge():
    from src.security.authority_audit import _principal_of, redact_command

    for cmd, secret in [
        ("PASSWORD=hunter2secret run", "hunter2secret"),
        ("curl https://user:hunter2secret@host/x", "hunter2secret"),
        ("run --otp 123456 --cookie session=abc123", "123456"),
        ("run --cookie session=abc123", "abc123"),
        ("AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI run", "wJalrXUtnFEMI"),
        ("run --dsn postgres://u:hunter2@h/db", "hunter2"),
        ("echo 'password: hunter2secret'", "hunter2secret"),
        ("run --pin=9999", "9999"),
        ("curl -H 'Authorization: Basic dXNlcjpwYXNz' x", "dXNlcjpwYXNz"),
    ]:
        assert secret not in redact_command(cmd), cmd
    assert redact_command("copy a.txt b.txt --verbose") == \
        "copy a.txt b.txt --verbose"
    assert _principal_of({"principal": ["evil"]}) == "unknown"
    assert "\n" not in _principal_of("alice\nforged")


def test_permission_audit_garbage_fail_closed():
    from src.security.permission_audit import build_permission_audit

    class Svc:
        def __init__(self, agents, audit):
            self.agents, self.audit = agents, audit

        def list_agent_permissions(self, ids):
            self.ids = ids
            return self.agents

        def list_audit(self, _x, limit):
            self.limit = limit
            return self.audit

    svc = Svc([{"agent_id": "a", "mode": "all_open", "expires_at": None,
                "paused": "false", "expired": "false",
                "grants": {"t": {"delete": "granted"}},
                "granted_at": "2999-01-01T00:00:00Z"}], [])
    report = build_permission_audit(svc, stale_days=90,
                                    now="2026-12-26T00:00:00Z")
    kinds = {f["kind"] for f in report["findings"]}
    assert "paused_with_grants" not in kinds
    assert "expired_binding" not in kinds
    assert "stale_risky_grant" not in kinds
    assert report["agents"][0]["paused"] is False
    # garbage inputs refuse instead of silently widening / crashing oddly
    for kwargs in ({"agent_ids": "alice"}, {"stale_days": -1},
                   {"stale_days": "90"}, {"now": "garbage"},
                   {"audit_limit": "x"}, {"audit_limit": True}):
        with pytest.raises(ValueError):
            build_permission_audit(svc, **kwargs)
    with pytest.raises(ValueError):
        build_permission_audit(Svc(["notdict"], []))
    with pytest.raises(ValueError):
        build_permission_audit(Svc([{"agent_id": "a", "grants": ["x"]}], []))
    with pytest.raises(ValueError):
        build_permission_audit(Svc([], "notlist"))
    # garbage expiry must not suppress the all_open finding
    svc2 = Svc([{"agent_id": "a", "mode": "ALL_OPEN",
                 "expires_at": "garbage", "grants": {}}], [])
    kinds = {f["kind"] for f in build_permission_audit(svc2)["findings"]}
    assert "all_open_no_expiry" in kinds


def test_audit_metrics_never_fake_green(monkeypatch):
    import src.kernels.audit as ka
    import src.reliability.audit_metrics as am

    monkeypatch.setattr(ka, "audit_failure_count", lambda: -5)
    monkeypatch.setattr(ka, "audit_stats", lambda: {"total_events": -3})
    monkeypatch.setattr(ka, "verify_audit_integrity",
                        lambda: ("false", 10))
    status = am.refresh_audit_metrics(with_integrity_check="false")
    assert status["store_reachable"] is False
    assert status["integrity_ok"] is not True
    assert status["failures"] >= 0 and status["total_events"] >= 0


def test_reconciliation_pagination_and_garbage(tmp_path):
    from src.workflow.audit_reconciliation import (
        _approval_fact, _events_for_approval, _iter_approvals, write_report)

    class Loop:
        def list_approvals(self, status, limit, offset):
            return [{"approval_id": str(i)} for i in range(limit)]

    with pytest.raises(ValueError):
        _iter_approvals(Loop(), "approved")

    class BadEvents:
        def query_events(self, correlation_id, limit):
            return ["notdict", {"details": "notdict"},
                    {"details": {"action": "a", "approval_id": "1"},
                     "event_id": ["x"]}]

    found = _events_for_approval(BadEvents(), "1", "", "a")
    assert found == []
    with pytest.raises(ValueError):
        _approval_fact(BadEvents(), "notdict")
    # report write is atomic: garbage report leaves prior evidence intact
    path = tmp_path / "report.json"
    path.write_text('{"old": true}\n')
    with pytest.raises((TypeError, ValueError)):
        write_report({"a": object()}, str(path))
    assert path.read_text() == '{"old": true}\n'


def test_trail_details_keep_finite_floats():
    """Regression (CI 52037203160): finite floats fell through
    export_redact_or_none to None, so every capability audit carrying
    duration_ms was dropped as 'garbage audit shape'."""
    from src.common.audit_value import export_redact_or_none, trail_details_or_none

    assert trail_details_or_none({"duration_ms": 1.23}) == {"duration_ms": 1.23}
    assert export_redact_or_none({"a": [1.5, -0.0]}) == {"a": [1.5, -0.0]}
    assert export_redact_or_none({"a": float("inf")}) is None
    assert export_redact_or_none({"a": float("nan")}) is None
