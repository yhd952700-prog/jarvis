"""建单幂等扫查：日程/记账/确认入账 Idempotency-Key 回放只建一份。

重试/双击/网络重发此前每发新建一行：日程重复、账目重复计金额。
口径与 gateway/idempotency.py 一致：同键同体回放原结果、同键异体
409、无键行为不变（同文两笔合法）。
"""
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.calendar_ledger.calendar_store import CalendarStore
from src.calendar_ledger.ledger import LedgerStore
from src.gateway import calendar_ledger as cl
from src.gateway.idempotency import _reset_idempotency_store


@pytest.fixture()
def stores(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB", str(tmp_path / "idem.db"))
    _reset_idempotency_store()
    cal = CalendarStore(path=tmp_path / "cal.db")
    led = LedgerStore(path=tmp_path / "led.db")
    monkeypatch.setattr(cl, "_calendar_store", lambda: cal)
    monkeypatch.setattr(cl, "_ledger_store", lambda: led)
    yield cal, led
    _reset_idempotency_store()


CTX = SimpleNamespace(principal="boss", subtree=("boss",), is_root=True)


def _body(resp):
    import json
    return json.loads(resp.body) if hasattr(resp, "body") else resp


def test_event_same_key_replays_one(stores):
    cal, _ = stores
    body = cl.CalendarCreate(
        title="晨会", start=datetime(2026, 12, 27, 9, tzinfo=timezone.utc))
    r1 = _body(cl.create_event(body, CTX, idempotency_key="ev-1"))
    r2 = _body(cl.create_event(body, CTX, idempotency_key="ev-1"))
    assert r1["id"] == r2["id"]
    assert len(cal.list()) == 1
    # 无键同文仍可建第二条（合法同名日程）
    cl.create_event(body, CTX)
    assert len(cal.list()) == 2


def test_expense_same_key_replays_one_and_reuse_conflicts(stores):
    _, led = stores
    body = cl.ExpenseCreate(occurred_on=date(2026, 12, 26),
                            amount_cents=3550, merchant="咖啡")
    r1 = _body(cl.create_expense(body, CTX, idempotency_key="ex-1"))
    r2 = _body(cl.create_expense(body, CTX, idempotency_key="ex-1"))
    assert r1["id"] == r2["id"]
    assert len(led.list()) == 1
    other = cl.ExpenseCreate(occurred_on=date(2026, 12, 26),
                             amount_cents=9999, merchant="咖啡")
    with pytest.raises(HTTPException) as ei:
        cl.create_expense(other, CTX, idempotency_key="ex-1")
    assert ei.value.status_code == 409
    assert len(led.list()) == 1


def test_confirm_expense_same_key_replays_one(stores):
    _, led = stores
    body = cl.ExpenseConfirm(occurred_on=date(2026, 12, 26),
                             amount_cents=1200, ocr_text="合计 12.00")
    r1 = _body(cl.confirm_expense(body, CTX, idempotency_key="cf-1"))
    r2 = _body(cl.confirm_expense(body, CTX, idempotency_key="cf-1"))
    assert r1["id"] == r2["id"]
    assert len(led.list()) == 1
