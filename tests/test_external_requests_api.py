"""通用外部请求 HTTP 面测试：Space 门、审批卡只建不发、破底线拦截。

发送动作只建既有审批中心 action_card（审计先行），批准后同步为
待发送；本面无任何外发路径。前端在工作面任务岛消费，单通道、
双入口 md5 一致、不新增一级入口。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent

# 同 test_external_requests 口径：公开快照排除 skills/trade-*，
# 定价适配器整目录缺席 = 快照形态，只 skip 真依赖适配器的用例
# （_configure 入口）；目录在而文件缺 = 真损坏照常真红。不依赖
# 适配器的前端单通道用例照常真跑。
TRADE_SKILL_PRESENT = (ROOT / "skills/trade-sourcing").is_dir()
CATALOG = [{"sku": "CUSHION-01", "name": "Cushion Foundation",
            "keywords": ["cushion foundation", "cushion"],
            "supplier": "sim-a", "unit_cost": "1.39", "moq": 100,
            "unit": "pc", "flags": []}]
INQ = ("From: Alice <alice@example.com>\n"
       "Please quote cushion foundation 500 pcs.")
INQ_LOW = ("Hi, we want 200 pcs cushion foundation at USD 1.50/pc. "
           "Carol <carol@example.com>")


def _client(monkeypatch, tmp_path, *, member=True, write_ok=True):
    import src.gateway.external_requests_api as api
    from src.gateway.account_context import (
        AccountContext, require_account_principal,
        require_write_account_principal)
    from src.kernels.identity import _accounts

    store = tmp_path / "ext.json"
    monkeypatch.setattr(api, "_store_path", lambda: store)
    cards = {}

    def fake_create_card(req, principal):
        cards["card"] = (req["id"], principal)
        return "apr_api_1"

    monkeypatch.setattr(api, "_create_approval_card", fake_create_card)
    monkeypatch.setattr(
        api, "_approval_status",
        lambda aid, space_id=None: cards.get("decision", "pending"))

    def fake_space_context(context, space_id, required_roles=None):
        if not member:
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        if required_roles and not write_ok:
            raise HTTPException(403, detail={
                "code": "space_role_required",
                "message": "该操作需要更高的 Space 角色。"})
        from types import SimpleNamespace

        return SimpleNamespace(
            role="owner" if write_ok else "viewer")

    monkeypatch.setattr(api, "require_space_context",
                        fake_space_context)
    app = FastAPI()
    app.include_router(api.router)
    node = _accounts.AccountNode(principal="jarvis", parent_id=None,
                                 depth=0, root_id="jarvis")
    ctx = AccountContext(principal="jarvis", node=node,
                         subtree=("jarvis",))
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = \
        lambda: ctx
    return TestClient(app, raise_server_exceptions=False), cards


def _configure(client):
    if not TRADE_SKILL_PRESENT:
        pytest.skip(
            "skills/trade-sourcing excluded from this snapshot "
            "(trade skills are not shipped in the public "
            "repository); pricing adapter unavailable")
    resp = client.put("/v1/external-requests/profile", json={
        "space_id": "sp-a", "name": "贸易询盘",
        "catalog": CATALOG,
        "pricing_adapter":
            "skills/trade-sourcing/scripts/request_pricing.py",
        "floor_margin": "0.25", "followup_days": 3})
    assert resp.status_code == 200, resp.text


def test_register_draft_approval_ready_to_send_never_sent(
        monkeypatch, tmp_path):
    client, cards = _client(monkeypatch, tmp_path)
    _configure(client)
    resp = client.post("/v1/external-requests", json={
        "space_id": "sp-a", "raw_text": INQ, "source": "paste"})
    assert resp.status_code == 201, resp.text
    req = resp.json()
    assert req["status"] == "drafted"
    assert req["lines"][0]["unit_price"] == "2.78"
    assert req["draft"]["generation_mode"] == "template"
    rid = req["id"]

    resp = client.post(
        f"/v1/external-requests/{rid}/request-send-approval",
        json={"space_id": "sp-a"})
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "pending_approval"
    assert cards["card"][0] == rid

    cards["decision"] = "approved"
    resp = client.get(f"/v1/external-requests/{rid}",
                      params={"space_id": "sp-a"})
    assert resp.json()["status"] == "ready_to_send"
    assert resp.json()["sent_at"] is None

    resp = client.get("/v1/external-requests/status",
                      params={"space_id": "sp-a"})
    assert resp.json()["ready_to_send"] == 1


def test_below_floor_approval_blocked_409(monkeypatch, tmp_path):
    client, cards = _client(monkeypatch, tmp_path)
    _configure(client)
    resp = client.post("/v1/external-requests", json={
        "space_id": "sp-a", "raw_text": INQ_LOW, "source": "paste"})
    req = resp.json()
    assert req["below_floor"] is True
    resp = client.post(
        f"/v1/external-requests/{req['id']}/request-send-approval",
        json={"space_id": "sp-a"})
    assert resp.status_code == 409
    assert "card" not in cards  # 破底线绝不建审批卡


def test_space_permissions(monkeypatch, tmp_path):
    client, _ = _client(monkeypatch, tmp_path, member=False)
    assert client.get("/v1/external-requests/status",
                      params={"space_id": "sp-b"}).status_code == 404
    assert client.post("/v1/external-requests", json={
        "space_id": "sp-b", "raw_text": INQ}).status_code == 404
    client2, _ = _client(monkeypatch, tmp_path, write_ok=False)
    assert client2.get("/v1/external-requests/status",
                       params={"space_id": "sp-a"}).status_code == 200
    assert client2.post("/v1/external-requests", json={
        "space_id": "sp-a", "raw_text": INQ}).status_code == 403


def test_cross_space_request_not_visible(monkeypatch, tmp_path):
    client, _ = _client(monkeypatch, tmp_path)
    _configure(client)
    rid = client.post("/v1/external-requests", json={
        "space_id": "sp-a", "raw_text": INQ}).json()["id"]
    # 同一成员门下换 space_id 查：核心按不存在 404，不串 Space
    resp = client.get(f"/v1/external-requests/{rid}",
                      params={"space_id": "sp-other"})
    assert resp.status_code == 404


def test_frontend_work_surface_single_channel():
    island = (ROOT / "frontend/src/workbench/task-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "外部请求" in island
    assert "onInquiryCreate" in island
    assert "function inquirySnapshot()" in page
    assert page.count('"/v1/external-requests/status"') == 1
    assert page.count("A.externalRequestStatus(") == 1
    for label in ("待审批", "待发送", "破底线", "未匹配", "跟进到期"):
        assert label in page or label in island, label
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench
