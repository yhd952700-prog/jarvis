"""办公簇网关+Adapter+UI 入口测试（2026-12-23）。

网关 /v1/office/*：Space 服务端验成员（非成员中性 404）、跨 Space
批注/签台账不可见不可改、不自批、legally_signed/sent_externally/
auto_booked/saved 恒 False。UI：Adapter 方法与工作页办公卡在位，
不新增一级入口。
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway import office_api

ROOT = Path(__file__).resolve().parents[1]
UTC = timezone.utc
T0 = datetime(2026, 12, 24, 9, 0, tzinfo=UTC)


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_OFFICE_COMMENTS_DB",
                       str(tmp_path / "comments.db"))
    monkeypatch.setenv("JARVIS_OFFICE_ESIGN_DB", str(tmp_path / "esign.db"))

    def fake_space_gate(ctx, space_id, required_roles=None):
        # 只放行 s1/s2 两个真实空间，其余中性 404（与 space_guard 同形）
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(office_api, "require_space_context", fake_space_gate)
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

    monkeypatch.setattr(office_api, "_read_gate", fake_read_gate)
    monkeypatch.setattr(office_api, "_write_gate", fake_write_gate)
    monkeypatch.setattr(office_api, "_calendar_events", lambda ctx: [
        {"id": "e1", "title": "周会", "start": T0,
         "end": T0 + timedelta(hours=1)}])
    app = FastAPI()
    app.include_router(office_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    return TestClient(app, raise_server_exceptions=False)


def test_scheduling_conflicts_and_free_slots(client):
    r = client.post("/v1/office/scheduling/conflicts", json={
        "space_id": "s1", "start": (T0 + timedelta(minutes=30)).isoformat(),
        "end": (T0 + timedelta(hours=2)).isoformat()})
    assert r.status_code == 200, r.text
    assert [c["title"] for c in r.json()["conflicts"]] == ["周会"]
    r = client.post("/v1/office/scheduling/free-slots", json={
        "space_id": "s1", "window_start": T0.isoformat(),
        "window_end": (T0 + timedelta(hours=3)).isoformat(),
        "duration_minutes": 60})
    assert r.status_code == 200, r.text
    slots = r.json()["slots"]
    assert slots and slots[0]["start"].startswith("2026-12-24T10:00")


def test_scheduling_naive_time_and_unknown_space_rejected(client):
    r = client.post("/v1/office/scheduling/conflicts", json={
        "space_id": "s1", "start": "2026-12-24T09:30:00",
        "end": "2026-12-24T10:30:00"})
    assert r.status_code == 422
    r = client.post("/v1/office/scheduling/conflicts", json={
        "space_id": "nope", "start": T0.isoformat(),
        "end": (T0 + timedelta(hours=1)).isoformat()})
    assert r.status_code == 404


def test_minutes_align_unknown_speaker_honest(client):
    r = client.post("/v1/office/meeting-minutes/align", json={
        "space_id": "s1", "title": "周会", "date": "2026-12-24",
        "segments": [{"start": 0, "end": 5, "text": "开始吧"},
                     {"start": 6, "end": 9, "text": "好的"}],
        "turns": [{"start": 0, "end": 6, "speaker": "A"}],
        "speaker_names": {"A": "王五"}})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["transcript"][0]["speaker"] == "王五"
    assert body["transcript"][1]["speaker"] == "未知说话人"
    assert body["needs_review"] is True
    assert body["minutes_input"]["attendees"] == ["王五"]


def test_doc_comments_cross_space_invisible(client):
    r = client.post("/v1/office/doc-comments", json={
        "space_id": "s1", "doc_id": "doc1", "body": "这段要改",
        "anchor": {"page": 2, "quote": "原文"}, "author": "冒充者"})
    assert r.status_code == 201, r.text
    created = r.json()["comment"]
    assert created["author"] == "root"  # 作者只认 principal，不认 body
    cid = created["id"]
    r = client.get("/v1/office/doc-comments",
                   params={"space_id": "s2", "doc_id": "doc1"})
    assert r.json()["comments"] == []
    r = client.post(f"/v1/office/doc-comments/{cid}/resolve",
                    json={"space_id": "s2"})
    assert r.status_code == 404
    r = client.delete(f"/v1/office/doc-comments/{cid}",
                      params={"space_id": "s2"})
    assert r.status_code == 404
    r = client.post(f"/v1/office/doc-comments/{cid}/resolve",
                    json={"space_id": "s1"})
    assert r.status_code == 200 and r.json()["comment"]["resolved"] is True


def _esign_create(client):
    digest = hashlib.sha256(b"contract").hexdigest()
    r = client.post("/v1/office/esign", json={
        "space_id": "s1", "title": "服务合同", "document_sha256": digest,
        "signer_name": "李四", "signer_contact": "lisi@example.com",
        "created_by": "冒充者"})
    assert r.status_code == 201, r.text
    req = r.json()["request"]
    assert req["created_by"] == "root"
    assert req["legally_signed"] is False
    assert req["sent_externally"] is False
    return req["id"]


def test_esign_no_self_approve_and_flags_stay_false(client):
    rid = _esign_create(client)
    # 跳审批门直接记录发送/签署被拒
    r = client.post(f"/v1/office/esign/{rid}/record-external-send",
                    json={"space_id": "s1"})
    assert r.status_code == 422
    r = client.post(f"/v1/office/esign/{rid}/request-approval",
                    json={"space_id": "s1"})
    assert r.status_code == 200, r.text
    # 创建/申请人 root 自批被拒（approver 只认 principal）
    r = client.post(f"/v1/office/esign/{rid}/record-approval",
                    json={"space_id": "s1", "approval_ref": "appr-1",
                          "approver": "别人"})
    assert r.status_code == 422
    assert "不自批" in r.text


def test_esign_cross_space_invisible(client):
    rid = _esign_create(client)
    r = client.get("/v1/office/esign", params={"space_id": "s2"})
    assert r.json()["requests"] == []
    r = client.post(f"/v1/office/esign/{rid}/request-approval",
                    json={"space_id": "s2"})
    assert r.status_code == 422  # 不存在或不在本 Space，不泄漏


def test_invoice_and_card_parse_never_booked_or_saved(client):
    r = client.post("/v1/office/invoice-fields/parse", json={
        "space_id": "s1",
        "text": "发票号码：12345678\n金额：100.00\n税额：13.00\n"
                "价税合计：113.00\n税率：13%"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["invoice_number"] == "12345678"
    assert body["auto_booked"] is False and body["needs_review"] is True
    r = client.post("/v1/office/business-card/parse", json={
        "space_id": "s1",
        "text": "张三\n某某有限公司\n销售经理\n138 0000 1111\n"
                "zhangsan@example.com"})
    assert r.status_code == 200, r.text
    card = r.json()
    assert card["name"] == "张三" and card["saved"] is False
    r = client.post("/v1/office/business-card/vcard",
                    json={"space_id": "s1", "card": card})
    assert r.status_code == 200, r.text
    assert "FN:张三" in r.json()["vcard"]
    assert r.json()["saved"] is False
    r = client.post("/v1/office/business-card/parse-vcard", json={
        "space_id": "s1", "text": r.json()["vcard"]})
    assert r.json()["name"] == "张三" and r.json()["saved"] is False
    r = client.post("/v1/office/invoice-fields/parse",
                    json={"space_id": "s1", "text": "  "})
    assert r.status_code == 422


def test_main_registers_office_router_with_human_gate():
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "from .office_api import router as office_router" in main
    assert ("app.include_router(office_router, "
            "dependencies=[Depends(_require_human)])") in main


def test_ui_adapter_and_office_card_wired_no_new_top_entry():
    html = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    for method in ("officeSchedulingConflicts", "officeFreeSlots",
                   "officeAlignMinutes", "officeListDocComments",
                   "officeAddDocComment", "officeResolveDocComment",
                   "officeDeleteDocComment", "officeListEsign",
                   "officeCreateEsign", "officeEsignAction",
                   "officeParseInvoice", "officeParseBusinessCard",
                   "officeBusinessCardVcard", "officeParseVcard"):
        assert f"{method}: {method}" in html, method
        assert f"A.{method}" in html, method  # officeRun 闭包真调用
    assert '"/v1/office/' in html
    # 办公卡只进工作页日历/文件内页，一级菜单不变
    assert "officeBody" in html
    assert 'st.tab==="calendar"||st.tab==="files"' in html
    for menu in ('"工作"', '"组织架构"', '"连接模型"', '"设置"'):
        assert menu in html
