"""owner-check-e: owner/connect summary verdict backfill judged."""
import pytest
from src.dual_engine import connect_apps_summary as cc
from src.dual_engine import owner_summary_judgement as oc
from src.gateway import owner_summary as osum
from src.gateway import connect_apps as gw
from src.integrations.connect_apps import ConnectAppsService

def test_owner_garbage_verdict_rejected(monkeypatch):
    def fake(method, space, params):
        if params.get("phase") == "window":
            return {"completed_hours": 24, "completed_since_kind": "finite",
                    "completed_since_value": 1700000000.0 - 86400}
        return {"rows": [{"key": "pending_approvals", "source": "x",
                          "available": "false", "count": "999",
                          "error": {"api_key": "SECRET"}}],
                "available": "false", "completed_hours": 999,
                "completed_since_kind": "finite",
                "completed_since_value": 0}
    monkeypatch.setattr(oc, "judge", fake)
    with pytest.raises(Exception) as exc:
        osum.owner_summary(None, now=1700000000.0, ledger=object())
    assert "SECRET" not in str(exc.value)

def test_owner_window_garbage_rejected(monkeypatch):
    monkeypatch.setattr(oc, "judge", lambda m, s, p: {
        "completed_hours": 999, "completed_since_kind": "evil",
        "completed_since_value": {"api_key": "SECRET"}})
    with pytest.raises(Exception) as exc:
        osum.owner_summary(None, now=1700000000.0, ledger=object())
    assert "SECRET" not in str(exc.value)

def test_connect_exceptions_wrap_rejected(monkeypatch):
    svc = object.__new__(ConnectAppsService)
    svc.list_accounts = lambda **f: [
        {"account_id": "a1", "status": "degraded"},
        {"account_id": "a2", "status": "connected"}]
    svc.incidents = lambda status=None: [
        {"account_id": "a1", "status": "open"},
        {"account_id": "a2", "status": "open"}]
    monkeypatch.setattr(cc, "judge_or_python_error", lambda m, p: {
        "attention_indices": [-1, True, 0, 0],
        "open_incident_indices": [-1],
        "count_entries": [{"kind": "str", "value": "degraded", "count": 1},
                          {"kind": "str", "value": "connected", "count": 1}],
        "needs_attention": "false", "open_incident_count": 999})
    with pytest.raises(Exception):
        svc.exception_center()

def test_connect_summary_fake_total_rejected(monkeypatch):
    monkeypatch.setattr(gw, "get_service", lambda: type("S", (), {
        "list_accounts": lambda self, **f: [{"status": "connected"}]})())
    monkeypatch.setattr(gw, "_list_filters", lambda c, s: {})
    monkeypatch.setattr(cc, "judge_or_python_error", lambda m, p: {
        "count_entries": [{"kind": "str", "value": "connected", "count": 1}],
        "statuses": ["connected"], "status_labels": {"connected": "x"},
        "tool_policies": ["allow"], "total_accounts": 999,
        "needs_attention": "false", "api_key": "SECRET"})
    with pytest.raises(Exception) as exc:
        gw.summary(space_id=None, context=object())
    assert "SECRET" not in str(exc.value)

def test_connect_activepieces_fake_verified_rejected(monkeypatch):
    monkeypatch.setattr(gw, "get_service", lambda: type("S", (), {
        "list_accounts": lambda self, **f: []})())
    monkeypatch.setattr(gw, "_list_filters", lambda c, s: {})
    monkeypatch.setattr(cc, "judge_or_python_error", lambda m, p: {
        "status": {"api_key": "SECRET"}, "status_kind": "str",
        "status_label": {"api_key": "SECRET"},
        "verified": "false", "can_connect": "false"})
    with pytest.raises(Exception) as exc:
        gw._activepieces_status(object(), None)
    assert "SECRET" not in str(exc.value)
