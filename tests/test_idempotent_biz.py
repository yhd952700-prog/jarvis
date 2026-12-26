"""建单幂等扫查第二批（登记面）：biz 合同/供应商报价/社媒草稿。

重试/双击/网络重发此前每发新建一行：合同台账重复提醒、报价重复
进比价、社媒草稿重复排期。口径与 gateway/idempotency.py 一致：
同键同体回放原结果、同键异体 409、无键行为不变（同文两份合法）。
Space 写门在幂等包装前执行，非成员不落幂等表也不回放。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import biz_api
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
    monkeypatch.setenv("JARVIS_CONTRACT_EXPIRY_STORE",
                       str(tmp_path / "contract.json"))
    monkeypatch.setenv("JARVIS_SUPPLIER_OFFERS_STORE",
                       str(tmp_path / "supplier.json"))
    monkeypatch.setenv("JARVIS_SOCIAL_QUEUE_STORE",
                       str(tmp_path / "social.json"))
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB", str(tmp_path / "idem.db"))
    _reset_idempotency_store()

    def fake_space_gate(ctx, space_id, required_roles=None):
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(biz_api, "require_space_context", fake_space_gate)
    app = FastAPI()
    app.include_router(biz_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    yield TestClient(app, raise_server_exceptions=False)
    _reset_idempotency_store()


def test_contract_same_key_replays_one(client):
    payload = {"space_id": "s1", "title": "供货框架协议",
               "counterparty": "Supplier X", "expires_on": "2027-01-15",
               "lead_days": 30}
    r1 = client.post("/v1/biz/contracts", json=payload,
                     headers={"Idempotency-Key": "ct-1"})
    r2 = client.post("/v1/biz/contracts", json=payload,
                     headers={"Idempotency-Key": "ct-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["contract"]["id"] == r2.json()["contract"]["id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    rows = client.get("/v1/biz/contracts",
                      params={"space_id": "s1"}).json()["contracts"]
    assert len(rows) == 1
    # 无键同文仍可建第二份（合法同名合同）
    r3 = client.post("/v1/biz/contracts", json=payload)
    assert r3.status_code == 201, r3.text
    rows = client.get("/v1/biz/contracts",
                      params={"space_id": "s1"}).json()["contracts"]
    assert len(rows) == 2


def test_offer_same_key_replays_one_and_reuse_conflicts(client):
    payload = {"space_id": "s1", "sku": "CUSHION-01",
               "supplier": "sup-a", "unit_cost": "1.39", "moq": 100,
               "freight_per_unit": "0.10"}
    r1 = client.post("/v1/biz/supplier-offers", json=payload,
                     headers={"Idempotency-Key": "of-1"})
    r2 = client.post("/v1/biz/supplier-offers", json=payload,
                     headers={"Idempotency-Key": "of-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["offer"]["id"] == r2.json()["offer"]["id"]
    rows = client.get("/v1/biz/supplier-offers",
                      params={"space_id": "s1"}).json()["offers"]
    assert len(rows) == 1
    other = dict(payload, unit_cost="9.99")
    r3 = client.post("/v1/biz/supplier-offers", json=other,
                     headers={"Idempotency-Key": "of-1"})
    assert r3.status_code == 409, r3.text
    rows = client.get("/v1/biz/supplier-offers",
                      params={"space_id": "s1"}).json()["offers"]
    assert len(rows) == 1


def test_social_draft_same_key_replays_one(client):
    payload = {"space_id": "s1", "platform": "instagram",
               "text": "New arrivals are here",
               "scheduled_at": "2027-01-01T09:00:00+08:00"}
    r1 = client.post("/v1/biz/social-drafts", json=payload,
                     headers={"Idempotency-Key": "sd-1"})
    r2 = client.post("/v1/biz/social-drafts", json=payload,
                     headers={"Idempotency-Key": "sd-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["draft"]["id"] == r2.json()["draft"]["id"]
    assert r2.json()["published"] is False
    rows = client.get("/v1/biz/social-drafts",
                      params={"space_id": "s1"}).json()["drafts"]
    assert len(rows) == 1
