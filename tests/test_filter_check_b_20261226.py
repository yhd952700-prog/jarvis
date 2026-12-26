"""filter-check-b: unknown enum filters must not silently read empty.

Precedent: scheduler jobs invalid status -> 422 not silent empty
(test_scheduler_next_slice).  The same judgement now covers the
remaining status/kind/category/scope filter surfaces, empty text
filters (= no filter, never a literal empty match), overlong
filter text (was an uncaught ValueError -> 500 on several
handlers), and audit time windows (NaN/inf/inverted silently
returned an empty list indistinguishable from "no events").
"""
import math

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_time_window_authority():
    from src.common.filter_value import filter_time_window

    assert filter_time_window(None, None) == (None, None)
    assert filter_time_window(10, 20) == (10.0, 20.0)
    assert filter_time_window(20, 20) == (20.0, 20.0)
    assert filter_time_window(-5, None) == (-5.0, None)
    for since, until in [(math.nan, None), (None, math.inf),
                         (math.inf, None), (30, 20),
                         ("10", None), (True, None), ([], None)]:
        with pytest.raises(ValueError):
            filter_time_window(since, until)


class _ApprovalStore:
    def list_approvals(self, **kwargs):
        status = kwargs.get("status")
        rows = [
            {"status": "pending", "kind": "plan",
             "owner_account_id": "a", "expires_at": None},
            {"status": "approved", "kind": "action_card",
             "owner_account_id": "a", "expires_at": None},
        ]
        if status is not None:
            rows = [r for r in rows if r["status"] == status]
        return rows


def test_visible_approvals_unknown_status_raises_not_empty():
    from src.gateway.approvals import visible_approvals

    store = _ApprovalStore()
    with pytest.raises(ValueError):
        visible_approvals(None, ["a"], status="bogus", store=store)
    with pytest.raises(ValueError):
        visible_approvals(None, ["a"], status="x" * 2000, store=store)
    # canonical spelling still works, empty = no filter
    assert len(visible_approvals(
        None, ["a"], status=" Pending ", store=store)) == 1
    assert len(visible_approvals(
        None, ["a"], status="", store=store)) == 2
    # kind filter is case/whitespace-insensitive like status
    assert len(visible_approvals(
        None, ["a"], kind=" PLAN ", store=store)) == 1


def _triage_client():
    from src.gateway.inbox_triage import build_router

    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: object()))
    return TestClient(app, raise_server_exceptions=False)


def test_triage_unknown_status_category_422():
    client = _triage_client()
    assert client.get("/v1/inbox/triage",
                      params={"status": "bogus"}).status_code == 422
    assert client.get("/v1/inbox/triage",
                      params={"category": "bogus"}).status_code == 422
    assert client.get("/v1/inbox/triage",
                      params={"status": "x" * 2000}).status_code == 422
    for params in ({"status": "active"}, {"status": " New "},
                   {"category": "calendar_conflict"},
                   {"category": " Inquiry "}, {"status": ""}):
        resp = client.get("/v1/inbox/triage", params=params)
        assert resp.status_code == 200, (params, resp.text)


def test_workflow_runs_unknown_status_422(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    from src.gateway.workflow import build_router
    from src.workflow import store as wf_store

    wf_store.reset_workflow_stores()
    try:
        app = FastAPI()
        app.include_router(
            build_router(viewer_dependency=lambda: object()))
        client = TestClient(app, raise_server_exceptions=False)
        assert client.get("/v1/workflow/runs",
                          params={"status": "bogus"}).status_code == 422
        assert client.get(
            "/v1/workflow/runs",
            params={"status": "x" * 2000}).status_code == 422
        for params in ({"status": " Pending "}, {"status": ""}, {}):
            resp = client.get("/v1/workflow/runs", params=params)
            assert resp.status_code == 200, (params, resp.text)
    finally:
        wf_store.reset_workflow_stores()


def test_inbox_empty_channel_source_is_no_filter(monkeypatch):
    from src.gateway import a2a, inbox_store
    from src.gateway.inbox import build_router

    state = {"notifications": [{
        "id": "n1", "kind": "done", "title": "hi", "body": "x",
        "owner": "", "created_at": "2026-12-03T10:00:00+00:00",
        "acked": False,
    }], "pending_confirmations": [], "inbox_read": []}
    monkeypatch.setattr(a2a, "load_state", lambda: state)
    monkeypatch.setattr(a2a, "save_state", lambda new: None)
    monkeypatch.setattr(inbox_store, "load_external_messages", lambda: [])
    app = FastAPI()
    app.include_router(build_router())
    client = TestClient(app, raise_server_exceptions=False)
    for params in ({"channel": ""}, {"channel": "  "},
                   {"source": ""}, {"channel": " A2A "},
                   {"source": " NOTIFICATION "}):
        resp = client.get("/v1/inbox/messages", params=params)
        assert resp.status_code == 200, (params, resp.text)
        assert resp.json()["total"] >= 1, params
    assert client.get(
        "/v1/inbox/messages",
        params={"channel": "x" * 2000}).status_code == 422


def test_enum_surfaces_wired_to_authority():
    """Handlers that need auth fixtures still route through
    enum_filter (source guard, same style as other check batches)."""
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1]
    expectations = {
        "src/gateway/identity.py": ["enum_filter(kind",
                                    "enum_filter(status",
                                    "enum_filter(scope"],
        "src/gateway/permission_center_api.py": ["enum_filter("],
        "src/gateway/connections.py": ["enum_filter(status"],
        "src/gateway/approvals.py": ["enum_filter(status"],
        "src/gateway/approvals_center.py": ["enum_filter(status"],
        "src/gateway/audit.py": ["filter_time_window"],
        "src/gateway/events.py": ["filter_time_window"],
    }
    for rel, needles in expectations.items():
        text = (root / rel).read_text(encoding="utf-8")
        for needle in needles:
            assert needle in text, (rel, needle)
