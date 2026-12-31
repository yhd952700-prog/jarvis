"""建单幂等扫查第三批（登记面）：life 旅行/学习卡 + support 工单。

重试/双击此前每发新建一行：旅行台账重复、学习卡重复进复习队列、
工单重复排队。口径与 gateway/idempotency.py 一致：同键同体回放
原结果、同键异体 409、无键行为不变。Space 写门在包装前执行。
support /feedback 与 /tickets 同为建单面，两路都接（路径入指纹）。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import life_api, support_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.idempotency import _reset_idempotency_store


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_LIFE_TRIPS_STORE",
                       str(tmp_path / "trips.json"))
    monkeypatch.setenv("JARVIS_LIFE_STUDY_STORE",
                       str(tmp_path / "study.json"))
    monkeypatch.setenv("JARVIS_SUPPORT_TICKETS_FILE",
                       str(tmp_path / "tickets.json"))
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB", str(tmp_path / "idem.db"))
    _reset_idempotency_store()

    def fake_space_gate(ctx, space_id, required_roles=None):
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(life_api, "require_space_context", fake_space_gate)
    app = FastAPI()
    app.include_router(life_api.router)
    app.include_router(support_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    yield TestClient(app, raise_server_exceptions=False)
    _reset_idempotency_store()


def test_trip_same_key_replays_one(client):
    payload = {"space_id": "s1", "title": "大阪行", "start": "2027-03-01",
               "end": "2027-03-04", "destination": "Osaka"}
    r1 = client.post("/v1/life/trips", json=payload,
                     headers={"Idempotency-Key": "trip-1"})
    r2 = client.post("/v1/life/trips", json=payload,
                     headers={"Idempotency-Key": "trip-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["trip"]["id"] == r2.json()["trip"]["id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    rows = client.get("/v1/life/trips",
                      params={"space_id": "s1"}).json()
    trips = rows["trips"] if isinstance(rows, dict) else rows
    assert len(trips) == 1
    r3 = client.post("/v1/life/trips", json=payload)
    assert r3.status_code == 201, r3.text
    rows = client.get("/v1/life/trips",
                      params={"space_id": "s1"}).json()
    trips = rows["trips"] if isinstance(rows, dict) else rows
    assert len(trips) == 2


def test_card_same_key_replays_one_and_reuse_conflicts(client):
    payload = {"space_id": "s1", "deck": "日语", "front": "猫",
               "back": "ねこ", "today": "2026-12-26"}
    r1 = client.post("/v1/life/study/cards", json=payload,
                     headers={"Idempotency-Key": "card-1"})
    r2 = client.post("/v1/life/study/cards", json=payload,
                     headers={"Idempotency-Key": "card-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["card"]["id"] == r2.json()["card"]["id"]
    due = client.get("/v1/life/study/due",
                     params={"space_id": "s1",
                             "today": "2026-12-26"}).json()
    assert due["count"] == 1
    other = dict(payload, back="いぬ")
    r3 = client.post("/v1/life/study/cards", json=other,
                     headers={"Idempotency-Key": "card-1"})
    assert r3.status_code == 409, r3.text


def test_ticket_and_feedback_same_key_replay_one(client):
    payload = {"subject": "按钮点不动", "body": "设置页保存无反应",
               "category": "bug"}
    r1 = client.post("/v1/support/tickets", json=payload,
                     headers={"Idempotency-Key": "tk-1"})
    r2 = client.post("/v1/support/tickets", json=payload,
                     headers={"Idempotency-Key": "tk-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["ticket"]["id"] == r2.json()["ticket"]["id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    rows = client.get("/v1/support/tickets").json()
    assert rows["count"] == 1
    # /feedback 同为建单面，独立键同样只建一张
    r3 = client.post("/v1/support/feedback", json=payload,
                     headers={"Idempotency-Key": "fb-1"})
    r4 = client.post("/v1/support/feedback", json=payload,
                     headers={"Idempotency-Key": "fb-1"})
    assert r3.status_code == r4.status_code == 201, r4.text
    assert r3.json()["ticket"]["id"] == r4.json()["ticket"]["id"]
    rows = client.get("/v1/support/tickets").json()
    assert rows["count"] == 2
