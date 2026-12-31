"""智能簇网关+Adapter+UI 入口测试（2026-12-23）。

网关 /v1/intelligence/*：Space 服务端验成员（非成员中性 404）、
跨 Space 经验候选不可见、auto_applied 恒 False（每响应）、记忆
整理只 dry-run 不删、决策/评分只建议不执行、不假装模型。
UI：Adapter 方法与任务/记忆内页宿主卡在位，不新增一级入口。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import intelligence_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.intelligence import ExperienceLedger

ROOT = Path(__file__).resolve().parents[1]


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture
def client(monkeypatch):
    def fake_space_gate(ctx, space_id, required_roles=None):
        # 只放行 s1/s2 两个真实空间，其余中性 404（与 space_guard 同形）
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(intelligence_api, "require_space_context",
                        fake_space_gate)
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

    monkeypatch.setattr(intelligence_api, "_read_gate", fake_read_gate)
    monkeypatch.setattr(intelligence_api, "_write_gate", fake_write_gate)
    monkeypatch.setattr(intelligence_api, "_experience",
                        ExperienceLedger())
    app = FastAPI()
    app.include_router(intelligence_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    return TestClient(app, raise_server_exceptions=False)


def _assert_not_applied(body):
    assert body["auto_applied"] is False


def test_overview_and_unknown_space_neutral_404(client):
    r = client.get("/v1/intelligence/overview", params={"space_id": "s1"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["capabilities"]) == 20
    assert body["memory_dry_run_only"] is True
    assert body["executed"] is False
    _assert_not_applied(body)
    r = client.get("/v1/intelligence/overview",
                   params={"space_id": "nope"})
    assert r.status_code == 404
    # 写端点同样 fail-closed
    r = client.post("/v1/intelligence/experience", json={
        "space_id": "nope", "key": "k", "text": "t",
        "evidence_ref": "e", "scope": "s"})
    assert r.status_code == 404


def test_decision_gate_and_scoring_advise_only(client):
    r = client.post("/v1/intelligence/decision/forecast-gate", json={
        "space_id": "s1", "sample_count": 3,
        "forecast": {"confidence": 0.9, "basis": "sales"},
        "action_kind": "order"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["decision_ready"] is False
    assert "insufficient_samples" in body["reasons"]
    assert body["executed"] is False
    assert body["approval_required"] is True
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/decision/score-options", json={
        "space_id": "s1",
        "options": [
            {"id": "A", "evidence_ref": "e1", "scores": {"cost": 8}},
            {"id": "B", "evidence_ref": "e2", "scores": {"cost": 5}},
            {"id": "X", "evidence_ref": "e3", "scores": {"cost": 10},
             "space_id": "s2"},
        ],
        "weights": {"cost": 1}})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["recommendation"] == "A"  # 跨 Space 的 X 被丢弃
    assert body["dropped_cross_space"] == 1
    assert body["decided_by_hughes"] is False
    _assert_not_applied(body)


def test_risk_opportunity_no_fabricated_probability(client):
    r = client.post("/v1/intelligence/decision/risk-signals", json={
        "space_id": "s1", "signals": [
            {"name": "stock", "value": 3, "threshold": 5,
             "direction": "below", "samples": 2}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["alerts"] == ["stock"]
    assert body["signals"][0]["probability"] is None
    assert body["auto_action_taken"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/decision/opportunity-cards", json={
        "space_id": "s1", "now": "2026-12-23T00:00:00+00:00",
        "signals": [
            {"title": "新需求", "source": "rss",
             "observed_at": "2026-12-22T00:00:00+00:00",
             "relevance": 2},
            {"title": "无来源", "observed_at": "2026-12-22"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["cards"]) == 1
    assert body["rejected"] == 1
    assert body["contacted_anyone"] is False
    _assert_not_applied(body)


def test_correction_postmortem_and_experience_cross_space(client):
    r = client.post("/v1/intelligence/correction/retry-gate", json={
        "space_id": "s1", "action_kind": "send",
        "attempts": [{"failure_class": "timeout"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["verdict"] == "approval_required_no_auto_retry"
    assert body["auto_retry"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/correction/postmortem-check", json={
        "space_id": "s1", "record": {"root_cause": "x"}})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["complete"] is False
    assert body["entered_memory"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/experience", json={
        "space_id": "s1", "key": "quote", "text": "先核运费",
        "evidence_ref": "task-1", "scope": "trade"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["candidate"]["status"] == "candidate"
    assert body["candidate"]["auto_applied"] is False
    assert body["persisted"] is False
    _assert_not_applied(body)

    r = client.get("/v1/intelligence/experience",
                   params={"space_id": "s2"})
    assert r.status_code == 200, r.text
    assert r.json()["candidates"] == []  # 跨 Space 不可见
    r = client.get("/v1/intelligence/experience",
                   params={"space_id": "s1"})
    assert len(r.json()["candidates"]) == 1
    _assert_not_applied(r.json())


def test_causal_sandbox_eval_plan_clarify_conflict(client):
    r = client.post("/v1/intelligence/causal/check", json={
        "space_id": "s1", "edges": [["a", "b"]], "treatment": "a",
        "outcome": "b", "confounders_declared": False,
        "sample_count": 5, "refutation_done": False})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["identifiable"] is False
    assert body["effect_estimate"] is None
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/sandbox/state", json={
        "space_id": "s1", "initial": {"stock": 10},
        "transitions": [{"deltas": {"stock": -3}}],
        "nonnegative_keys": ["stock"]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["final"]["stock"] == 7
    assert body["is_world_model"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/evaluate/verdict", json={
        "space_id": "s1",
        "deterministic_checks": [{"name": "t", "passed": False}],
        "judge_score": 0.99})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["verdict"] == "fail"  # 确定性检查压过 judge
    assert body["judge_is_signal_only"] is True
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/plan/validate", json={
        "space_id": "s1", "steps": [
            {"id": "s1", "deps": []},
            {"id": "s2", "deps": ["s1"], "kind": "send"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["valid"] is False
    assert body["executed"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/clarify/policy", json={
        "space_id": "s1", "missing_params": ["地址"], "risk": "high",
        "reversible": False})
    assert r.status_code == 200, r.text
    assert r.json()["action"] == "ask_with_options_and_recommendation"
    _assert_not_applied(r.json())

    r = client.post("/v1/intelligence/conflict/scan", json={
        "space_id": "s1", "records": [
            {"key": "price", "value": 1, "source": "A"},
            {"key": "price", "value": 2, "source": "B"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["conflicts"]) == 1
    assert body["conflicts"][0]["auto_resolved"] is False
    _assert_not_applied(body)


def test_recommend_intent_emotion_multimodal(client):
    r = client.post("/v1/intelligence/recommend/rule", json={
        "space_id": "s1",
        "items": [{"id": "i1", "tags": ["a"], "quality": 5}],
        "preferences": {"a": 2}})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["model_used"] is False
    assert body["mode"] == "rule_cold_start"
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/intent/gate", json={
        "space_id": "s1", "text": "把报告发送给客户"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["intent"] == "send"
    assert body["high_risk"] is True
    assert body["permission_granted"] is False
    _assert_not_applied(body)

    # 拒绝对机主本人建情感画像
    r = client.post("/v1/intelligence/emotion/triage", json={
        "space_id": "s1", "messages": [
            {"id": "m1", "subject_kind": "owner",
             "sentiment_score": -0.9}]})
    assert r.status_code == 422

    r = client.post("/v1/intelligence/emotion/triage", json={
        "space_id": "s1", "messages": [
            {"id": "m1", "sentiment_score": -0.9}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["queue"][0]["priority"] == "human_first"
    assert body["auto_replied"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/multimodal/manifest", json={
        "space_id": "s1", "items": [
            {"modality": "image", "ref": "img-1",
             "engine_status": "unavailable"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["complete"] is False
    assert body["fabricated"] is False
    _assert_not_applied(body)


def test_graph_summary_memory_dry_run_only(client):
    r = client.post("/v1/intelligence/graph/path-check", json={
        "space_id": "s1", "at_time": "2026-12-23T00:00:00+00:00",
        "triples": [
            {"subject": "A", "predicate": "works_at", "object": "B",
             "valid_from": "2026-01-01T00:00:00+00:00"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["active"]) == 1
    assert body["second_authority"] is False
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/summary/extractive", json={
        "space_id": "s1", "max_sentences": 1, "sentences": [
            {"text": "销量增长 12%。", "source_ref": "r1"},
            {"text": "天气晴朗。", "source_ref": "r2"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["model_used"] is False
    assert body["source_refs"]
    _assert_not_applied(body)

    r = client.post("/v1/intelligence/memory/consolidation-plan", json={
        "space_id": "s1", "now": "2026-12-23T00:00:00+00:00",
        "entries": [
            {"id": "m1", "text": "同一条"},
            {"id": "m2", "text": "同一条"},
            {"id": "m3", "text": "过期",
             "expires_at": "2026-01-01T00:00:00+00:00"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["duplicate_groups"] == [["m1", "m2"]]
    assert body["expired_ids"] == ["m3"]
    assert body["dry_run"] is True
    assert body["deletes_performed"] is False
    assert body["approval_required"] is True
    _assert_not_applied(body)


def test_invalid_input_422_not_fabricated(client):
    r = client.post("/v1/intelligence/decision/score-options", json={
        "space_id": "s1", "options": [], "weights": {}})
    assert r.status_code == 422
    r = client.post("/v1/intelligence/decision/forecast-gate", json={
        "space_id": "s1", "sample_count": 20,
        "forecast": {"confidence": 2, "basis": "x"},
        "action_kind": "read"})
    assert r.status_code == 422


def test_ui_adapter_and_host_card_present_no_new_entry():
    html = (ROOT / "ui2-clean" / "index.html").read_text(
        encoding="utf-8", errors="replace")
    for name in ("intelOverview", "intelForecastGate", "intelScoreOptions",
                 "intelRiskSignals", "intelOpportunityCards",
                 "intelRetryGate", "intelPostmortemCheck",
                 "intelAddExperience", "intelListExperience",
                 "intelCausalCheck", "intelStateSandbox",
                 "intelEvalVerdict", "intelPlanValidate",
                 "intelClarification", "intelConflictScan",
                 "intelRuleRecommend", "intelIntentGate",
                 "intelEmotionTriage", "intelMultimodalManifest",
                 "intelGraphPathCheck", "intelExtractiveSummary",
                 "intelMemoryPlan"):
        assert f"{name}: {name}" in html, name
    assert "/v1/intelligence" in html
    assert "function intelBody()" in html
    assert 'st.tab==="tasks"||st.tab==="memory")adv.push(intelBody())' \
        in html
    # 菜单不变：工作页 tab 清单五项（日历已升一级入口，Hughes
    # 2026-12-26 决策②；b39 守卫同口径），无智能一级入口
    assert ('[["tasks","任务"],["routines","例行"],'
            '["memory","记忆"],["knowledge","知识"],["files","文件与成果"]]'
            ) in html
    assert '[["calendar","日历"],["routines"' not in html
