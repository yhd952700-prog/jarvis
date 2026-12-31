"""生活簇网关+Adapter+UI 入口测试（2026-12-23）。

网关 /v1/life/*：Space 服务端验成员（非成员中性 404）、跨 Space
不可见不可改；健康面 Owner 专属——Bot 主体与普通成员即使是
Space 成员也 403（Bot 不可读恒守）、kind 白名单拒诊断；购物只
手动录入（来源+日期必填）不爬电商；预算读 finance_ledger 唯一
账本；booking_placed/order_placed/auto_scraped/bot_readable/
sent_externally 恒 False。UI：Adapter 方法与日历内页生活卡在位，
不新增一级入口。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import life_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)

ROOT = Path(__file__).resolve().parents[1]
STORES = {
    "JARVIS_LIFE_TRIPS_STORE": "trips.json",
    "JARVIS_LIFE_SHOPPING_STORE": "shopping.json",
    "JARVIS_LIFE_BUDGET_STORE": "budget.json",
    "JARVIS_LIFE_HEALTH_REMIND_STORE": "health.json",
    "JARVIS_LIFE_STUDY_STORE": "study.json",
    "JARVIS_LIFE_CARE_STORE": "care.json",
    "JARVIS_FINANCE_STORE": "finance.json",
}


def _owner_ctx():
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal="root", parent_id=None, depth=0, root_id="root")
    return AccountContext(principal="root", node=node, subtree=("root",))


def _member_ctx(principal="bot-1"):
    """非 Owner 主体（Bot/普通成员同形：账号树非根节点）。"""
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id="root", depth=1, root_id="root")
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


def _make_client(tmp_path, monkeypatch, ctx_factory):
    for env, name in STORES.items():
        monkeypatch.setenv(env, str(tmp_path / name))

    def fake_space_gate(ctx, space_id, required_roles=None):
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(life_api, "require_space_context", fake_space_gate)
    # Endpoints call the consolidated _read_gate/_write_gate
    # aliases (space_guard single authority); patching only
    # require_space_context left the real gate in place and
    # every s1/s2 request 404'd (CI 52920303145).
    def fake_read_gate(ctx, space_id):
        fake_space_gate(ctx, space_id)
        return space_id

    def fake_write_gate(ctx, space_id):
        fake_space_gate(ctx, space_id)
        return space_id

    monkeypatch.setattr(life_api, "_read_gate", fake_read_gate)
    monkeypatch.setattr(life_api, "_write_gate", fake_write_gate)
    app = FastAPI()
    app.include_router(life_api.router)
    app.dependency_overrides[require_account_principal] = ctx_factory
    app.dependency_overrides[require_write_account_principal] = ctx_factory
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    return _make_client(tmp_path, monkeypatch, _owner_ctx)


@pytest.fixture()
def bot_client(tmp_path, monkeypatch):
    return _make_client(tmp_path, monkeypatch, _member_ctx)


def test_trips_flow_and_cross_space_invisible(client):
    r = client.post("/v1/life/trips", json={
        "space_id": "s1", "title": "大阪", "start": "2027-03-01",
        "end": "2027-03-04", "destination": "Osaka"})
    assert r.status_code == 201, r.text
    assert r.json()["booking_placed"] is False
    tid = r.json()["trip"]["id"]
    r = client.post(f"/v1/life/trips/{tid}/items", json={
        "space_id": "s1", "kind": "transport", "title": "航班",
        "start": "2027-03-01T09:00", "end": "2027-03-01T13:00",
        "cost": "1200"})
    assert r.status_code == 201, r.text
    r = client.get(f"/v1/life/trips/{tid}/summary",
                   params={"space_id": "s1"})
    assert r.json()["cost_by_currency"] == {"CNY": "1200"}
    assert r.json()["booking_placed"] is False
    # 跨 Space 不可见不可改；未知 Space 中性 404
    r = client.get("/v1/life/trips", params={"space_id": "s2"})
    assert r.json()["trips"] == []
    r = client.get(f"/v1/life/trips/{tid}/summary",
                   params={"space_id": "s2"})
    assert r.status_code == 422
    r = client.get("/v1/life/trips", params={"space_id": "nope"})
    assert r.status_code == 404


def test_shopping_manual_only_never_scraped_or_ordered(client):
    r = client.post("/v1/life/shopping/offers", json={
        "space_id": "s1", "item": "耳机", "merchant": "A店",
        "price": "100", "shipping": "10", "source": "人工看店页",
        "recorded_at": "2026-12-20"})
    assert r.status_code == 201, r.text
    assert r.json()["auto_scraped"] is False
    assert r.json()["order_placed"] is False
    assert r.json()["offer"]["entry"] == "manual"
    # 来源必填：无来源拒绝（不许无源价冒充实时价）
    r = client.post("/v1/life/shopping/offers", json={
        "space_id": "s1", "item": "耳机", "merchant": "B店",
        "price": "90", "source": "", "recorded_at": "2026-12-20"})
    assert r.status_code == 422
    r = client.get("/v1/life/shopping/compare", params={
        "space_id": "s1", "item": "耳机", "today": "2026-12-23"})
    body = r.json()
    assert body["cheapest"] == "A店"
    assert body["auto_scraped"] is False and body["order_placed"] is False
    r = client.get("/v1/life/shopping/compare", params={
        "space_id": "s2", "item": "耳机", "today": "2026-12-23"})
    assert r.json()["offers"] == []


def test_household_budget_reads_single_ledger(client, tmp_path):
    from src.ai import finance_ledger as fl

    fp = tmp_path / "finance.json"
    fl.add_account(space_id="s1", name="现金", account_type="asset", path=fp)
    fl.add_account(space_id="s1", name="餐饮", account_type="expense",
                   path=fp)
    fl.post_entry(space_id="s1", entry_date="2026-12-05", memo="吃饭",
                  lines=[{"account": "餐饮", "amount": "300"},
                         {"account": "现金", "amount": "-300"}], path=fp)
    r = client.post("/v1/life/household/budget", json={
        "space_id": "s1", "account": "餐饮", "month": "2026-12",
        "cap": "250"})
    assert r.status_code == 201, r.text
    r = client.get("/v1/life/household/report", params={
        "space_id": "s1", "month": "2026-12"})
    row = r.json()["rows"][0]
    assert row["actual"] == "300" and row["over"] is True
    assert "finance_ledger" in r.json()["ledger"]
    # 跨 Space 科目不可设预算
    r = client.post("/v1/life/household/budget", json={
        "space_id": "s2", "account": "餐饮", "month": "2026-12",
        "cap": "1"})
    assert r.status_code == 422


def test_health_owner_flow_no_diagnosis(client):
    r = client.post("/v1/life/health/schedules", json={
        "space_id": "s1", "label": "维生素", "kind": "medication",
        "times": ["08:00", "20:00"]})
    assert r.status_code == 201, r.text
    assert r.json()["bot_readable"] is False
    assert r.json()["sent_externally"] is False
    sid = r.json()["schedule"]["id"]
    # 诊断类 kind 白名单拒绝
    r = client.post("/v1/life/health/schedules", json={
        "space_id": "s1", "label": "x", "kind": "diagnosis",
        "times": ["08:00"]})
    assert r.status_code == 422
    r = client.get("/v1/life/health/due", params={
        "space_id": "s1", "day": "2026-12-23"})
    assert [d["time"] for d in r.json()["due"]] == ["08:00", "20:00"]
    assert r.json()["bot_readable"] is False
    r = client.post("/v1/life/health/ack", json={
        "space_id": "s1", "schedule_id": sid, "day": "2026-12-23",
        "time": "08:00"})
    assert r.status_code == 200, r.text
    r = client.get("/v1/life/health/schedules", params={"space_id": "s1"})
    assert r.json()["count"] == 1 and r.json()["bot_readable"] is False
    # 跨 Space 计划不可确认
    r = client.post("/v1/life/health/ack", json={
        "space_id": "s2", "schedule_id": sid, "day": "2026-12-23",
        "time": "20:00"})
    assert r.status_code == 422
    r = client.delete("/v1/life/health", params={"space_id": "s1"})
    assert r.json()["deleted"] == 1


def test_health_bot_and_member_subjects_rejected(bot_client, client):
    # Owner 先建一条，Bot/成员主体随后全端点拒绝（即使 Space 合法）
    r = client.post("/v1/life/health/schedules", json={
        "space_id": "s1", "label": "维生素", "kind": "medication",
        "times": ["08:00"]})
    assert r.status_code == 201, r.text
    sid = r.json()["schedule"]["id"]
    for method, url, kwargs in (
            ("get", "/v1/life/health/schedules",
             {"params": {"space_id": "s1"}}),
            ("get", "/v1/life/health/due",
             {"params": {"space_id": "s1", "day": "2026-12-23"}}),
            ("post", "/v1/life/health/schedules",
             {"json": {"space_id": "s1", "label": "x",
                       "kind": "habit", "times": ["09:00"]}}),
            ("post", "/v1/life/health/ack",
             {"json": {"space_id": "s1", "schedule_id": sid,
                       "day": "2026-12-23", "time": "08:00"}}),
            ("delete", "/v1/life/health",
             {"params": {"space_id": "s1"}})):
        r = getattr(bot_client, method)(url, **kwargs)
        assert r.status_code == 403, (method, url, r.text)
        assert "维生素" not in r.text  # 不泄漏健康内容
    # 非健康面 Bot/成员仍按 Space 门正常（拒绝只限健康面）
    r = bot_client.get("/v1/life/trips", params={"space_id": "s1"})
    assert r.status_code == 200


def test_study_and_care_flow_cross_space(client):
    r = client.post("/v1/life/study/cards", json={
        "space_id": "s1", "deck": "英语", "front": "apple", "back": "苹果",
        "today": "2026-12-23"})
    assert r.status_code == 201, r.text
    cid = r.json()["card"]["id"]
    r = client.get("/v1/life/study/due", params={
        "space_id": "s1", "today": "2026-12-23"})
    assert r.json()["count"] == 1
    r = client.post(f"/v1/life/study/cards/{cid}/grade", json={
        "space_id": "s2", "quality": 5, "today": "2026-12-23"})
    assert r.status_code == 422
    r = client.post(f"/v1/life/study/cards/{cid}/grade", json={
        "space_id": "s1", "quality": 5, "today": "2026-12-23"})
    assert r.json()["card"]["due"] == "2026-12-24"

    r = client.post("/v1/life/care/people", json={
        "space_id": "s1", "name": "妈妈", "birthday": "1960-12-25",
        "last_contacted": "2026-09-01"})
    assert r.status_code == 201, r.text
    assert r.json()["sent_externally"] is False
    pid = r.json()["person"]["id"]
    r = client.get("/v1/life/care/due", params={
        "space_id": "s1", "today": "2026-12-23", "lead_days": 7})
    kinds = {d["kind"] for d in r.json()["due"]}
    assert "birthday" in kinds and r.json()["sent_externally"] is False
    r = client.get("/v1/life/care/people", params={"space_id": "s2"})
    assert r.json()["people"] == []
    r = client.post(f"/v1/life/care/people/{pid}/contacted", json={
        "space_id": "s1", "today": "2026-12-23"})
    assert r.json()["person"]["last_contacted"] == "2026-12-23"
    assert r.json()["sent_externally"] is False


def test_main_registers_life_router_with_human_gate():
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "from .life_api import router as life_router" in main
    assert ("app.include_router(life_router, "
            "dependencies=[Depends(_require_human)])") in main


def test_ui_adapter_and_life_card_wired_no_new_top_entry():
    html = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    for method in ("lifeListTrips", "lifeCreateTrip", "lifeAddTripItem",
                   "lifeTripSummary", "lifeAddOffer", "lifeCompareOffers",
                   "lifeSetBudget", "lifeHouseholdReport",
                   "lifeListHealthSchedules", "lifeAddHealthSchedule",
                   "lifeHealthDue", "lifeHealthAck", "lifeDeleteHealth",
                   "lifeAddCard", "lifeStudyDue", "lifeGradeCard",
                   "lifeListCarePeople", "lifeAddCarePerson", "lifeCareDue",
                   "lifeCareMark"):
        assert f"{method}: {method}" in html, method
        assert f"A.{method}" in html, method  # lifeRun 闭包真调用
    assert '"/v1/life/' in html
    # 生活卡只进日历内页，一级菜单不变
    assert "lifeBody" in html
    assert 'if(st.tab==="calendar")adv.push(lifeBody());' in html
    for menu in ('"工作"', '"组织架构"', '"连接模型"', '"设置"'):
        assert menu in html
