"""数据簇网关+Adapter+UI 入口测试（2026-12-23）。

网关 /v1/data/*：Space 服务端验成员（非成员中性 404）、跨 Space
竞品台账不可见不可改、电商域拒绝、异常不外发、问卷 PII 脱敏+
小样本抑制。UI：Adapter 方法与工作·成果内页数据卡在位，
不新增一级入口。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import data_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)

ROOT = Path(__file__).resolve().parents[1]


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPETITOR_WATCH_STORE",
                       str(tmp_path / "watch.json"))
    monkeypatch.setenv("JARVIS_ANOMALY_STORE",
                       str(tmp_path / "anomaly.json"))

    def fake_space_gate(ctx, space_id, required_roles=None):
        # 只放行 s1/s2 两个真实空间，其余中性 404（与 space_guard 同形）
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(data_api, "require_space_context", fake_space_gate)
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

    monkeypatch.setattr(data_api, "_read_gate", fake_read_gate)
    monkeypatch.setattr(data_api, "_write_gate", fake_write_gate)
    app = FastAPI()
    app.include_router(data_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    return TestClient(app, raise_server_exceptions=False)


def test_report_render_and_unknown_space_404(client):
    r = client.post("/v1/data/report/render", json={
        "space_id": "s1", "title": "周报", "format": "csv",
        "rows": [{"sku": "=cmd", "qty": 1}, {"sku": "A", "qty": 2}],
        "columns": ["sku", "qty"]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["row_count"] == 2
    assert "'=cmd" in body["content"]
    r = client.post("/v1/data/report/render", json={
        "space_id": "nope", "rows": [], "columns": ["sku"]})
    assert r.status_code == 404
    r = client.post("/v1/data/report/render", json={
        "space_id": "s1", "format": "pdf",
        "rows": [{"sku": "A"}], "columns": ["sku"]})
    assert r.status_code == 422  # PDF 不假做


def test_anomaly_evaluate_never_external_send(client):
    payload = {"space_id": "s1",
               "rules": [{"metric": "error_rate", "op": ">",
                          "threshold": 0.05, "cooldown_s": 3600}],
               "series": {"error_rate": [0.01, 0.09]}}
    r = client.post("/v1/data/anomaly/evaluate", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["count"] == 1
    assert body["external_send"] is False
    assert body["alerts"][0]["external_send"] is False
    # 冷却期内同 Space 不重复产出；他 Space 账本隔离仍可触发
    r = client.post("/v1/data/anomaly/evaluate", json=payload)
    assert r.json()["count"] == 0
    r = client.post("/v1/data/anomaly/evaluate",
                    json=dict(payload, space_id="s2"))
    assert r.json()["count"] == 1
    r = client.post("/v1/data/anomaly/evaluate",
                    json=dict(payload, space_id="nope"))
    assert r.status_code == 404


def test_competitor_watch_cross_space_and_ecommerce_refused(client):
    r = client.post("/v1/data/competitor/watches", json={
        "space_id": "s1", "name": "竞品官网",
        "url": "https://example.com/pricing"})
    assert r.status_code == 201, r.text
    assert r.json()["fetched"] is False
    wid = r.json()["watch"]["id"]
    # 电商域/私网/凭据 URL 登记即拒绝，不抓取
    for url in ("https://www.amazon.com/dp/x",
                "https://127.0.0.1/admin",
                "https://user:pass@example.com/"):
        r = client.post("/v1/data/competitor/watches", json={
            "space_id": "s1", "name": "x", "url": url})
        assert r.status_code == 422, url
    # 跨 Space 不可见、不可记快照、不可删（中性 404）
    r = client.get("/v1/data/competitor/watches",
                   params={"space_id": "s2"})
    assert r.json()["watches"] == []
    assert r.json()["fetched"] is False
    r = client.post(f"/v1/data/competitor/watches/{wid}/snapshot",
                    json={"space_id": "s2", "text": "价格 10"})
    assert r.status_code == 404
    r = client.delete(f"/v1/data/competitor/watches/{wid}",
                      params={"space_id": "s2"})
    assert r.status_code == 404
    # 本 Space 快照 diff 真值
    r = client.post(f"/v1/data/competitor/watches/{wid}/snapshot",
                    json={"space_id": "s1", "text": "价格 10\n库存 有"})
    assert r.status_code == 200, r.text
    assert r.json()["first"] is True
    assert r.json()["fetched"] is False
    r = client.post(f"/v1/data/competitor/watches/{wid}/snapshot",
                    json={"space_id": "s1", "text": "价格 12\n库存 有"})
    assert r.json()["changed"] is True
    assert r.json()["added_lines"] == ["价格 12"]
    r = client.delete(f"/v1/data/competitor/watches/{wid}",
                      params={"space_id": "s1"})
    assert r.status_code == 200
    assert r.json()["deleted"] is True


def test_market_intel_digest_dedupes_and_drops_foreign(client):
    r = client.post("/v1/data/market-intel/digest", json={
        "space_id": "s1",
        "entries": [
            {"title": "行业 报告", "summary": "增长", "source": "rss"},
            {"title": "行业报告", "summary": "重复"},
            {"title": "他空间条目", "space_id": "s2"}],
        "topics": {"增长": ["增长"]}})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["kept"] == 1
    assert body["duplicates_dropped"] == 1
    assert body["foreign_dropped"] == 1
    assert body["items"][0]["topics"] == ["增长"]
    r = client.post("/v1/data/market-intel/digest",
                    json={"space_id": "nope", "entries": []})
    assert r.status_code == 404


def test_survey_pii_redacted_and_small_sample_suppressed(client):
    questions = [
        {"id": "q1", "type": "choice", "options": ["好", "差"]},
        {"id": "q2", "type": "text"}]
    responses = [{"q1": "好", "q2": "联系 zhangsan@example.com"},
                 {"q1": "好", "q2": "电话 13800138000"},
                 {"q1": "差", "q2": "无"}]
    r = client.post("/v1/data/survey/analyze", json={
        "space_id": "s1", "questions": questions,
        "responses": responses, "min_sample": 3})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["questions"]["q1"]["counts"] == {"好": 2, "差": 1}
    samples = " ".join(body["questions"]["q2"]["samples"])
    assert "zhangsan@example.com" not in samples
    assert "13800138000" not in samples
    # 小样本整题抑制（防反推个人）
    r = client.post("/v1/data/survey/analyze", json={
        "space_id": "s1", "questions": questions,
        "responses": responses[:2], "min_sample": 3})
    assert r.json()["questions"]["q1"]["suppressed"] is True
    assert "counts" not in r.json()["questions"]["q1"]
    r = client.post("/v1/data/survey/analyze", json={
        "space_id": "nope", "questions": questions, "responses": []})
    assert r.status_code == 404


def test_main_registers_data_router_with_human_gate():
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "from .data_api import router as data_router" in main
    assert ("app.include_router(data_router, "
            "dependencies=[Depends(_require_human)])") in main


def test_ui_adapter_and_data_card_wired_no_new_top_entry():
    html = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    for method in ("dataRenderReport", "dataEvaluateAnomaly",
                   "dataListWatches", "dataAddWatch", "dataDeleteWatch",
                   "dataRecordSnapshot", "dataMarketDigest",
                   "dataAnalyzeSurvey"):
        assert f"{method}: {method}" in html, method
        assert f"A.{method}" in html, method  # dataRun 闭包真调用
    assert '"/v1/data' in html
    # 数据卡只进工作页文件与成果内页，一级菜单不变
    assert "dataBody" in html
    assert 'if(st.tab==="files")adv.push(dataBody())' in html
    for menu in ('"工作"', '"组织架构"', '"连接模型"', '"设置"'):
        assert menu in html
