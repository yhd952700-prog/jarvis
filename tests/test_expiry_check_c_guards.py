"""Expiry residual c guards: approvals remaining, OAuth expires_in
write faces, desktop auto-login session expiry."""
import math
import time
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.common.expiry_value import (
    expires_at_from_expires_in,
    remaining_seconds_or_none,
)
from src.desktop.auto_login import session_from_login


def test_remaining_seconds_judged():
    now = time.time()
    assert remaining_seconds_or_none(now + 120, now) in (119, 120)
    assert remaining_seconds_or_none(now - 5, now) == 0
    assert remaining_seconds_or_none(None, now) is None
    for bad in ["banana", str(now + 120), True, math.inf, math.nan,
                {"x": 1}, [now], 10 ** 30]:
        assert remaining_seconds_or_none(bad, now) is None


def test_approvals_summary_tampered_rows_no_crash(monkeypatch):
    import src.gateway.approvals as approvals

    now = time.time()
    rows = [
        {"status": "pending", "expires_at": "banana"},
        {"status": "pending", "expires_at": {"x": 1}},
        {"status": "pending", "expires_at": math.inf},
        {"status": "pending", "expires_at": now - 10},
        {"status": "pending", "expires_at": now + 120},
        {"status": "pending", "expires_at": None},
    ]
    store = SimpleNamespace(
        list_approvals=lambda **kw: rows if kw.get("offset", 0) == 0 else [],
        get_run=lambda _id: None,
    )
    monkeypatch.setattr(approvals, "get_workflow_store", lambda: store)
    monkeypatch.setattr(
        approvals, "approval_effective_status",
        lambda item, now=None: str(item.get("status") or ""))
    app = FastAPI()
    app.include_router(approvals.build_router())
    resp = TestClient(app, raise_server_exceptions=False).get(
        "/v1/approvals/summary")
    assert resp.status_code == 200
    body = resp.json()
    # garbage expiry reads expired (overdue), never crashes the table
    assert body["overdue"] == 4
    assert body["due_within_5m"] == 1


def test_expires_in_write_judged():
    now = time.time()
    got = expires_at_from_expires_in(3600, now)
    assert got is not None and now + 3599 <= got <= now + 3601
    assert expires_at_from_expires_in("3600", now) is not None
    for bad in [math.inf, math.nan, True, "inf", -5, 0, 10 ** 18,
                {"x": 1}, "banana", None]:
        assert expires_at_from_expires_in(bad, now) is None


def test_session_from_login_expiry_judged():
    now = time.time()
    ok = session_from_login({"token": "t", "expires_at": now + 600})
    assert ok["expiresAt"] == now + 600
    assert session_from_login(
        {"token": "t", "expires_at": str(int(now + 600))}
    )["expiresAt"] == float(int(now + 600))
    for bad in [math.inf, math.nan, True, "inf", 10 ** 30,
                {"x": 1}, "banana"]:
        got = session_from_login({"token": "t", "expires_at": bad})
        assert got["expiresAt"] == 0.0
