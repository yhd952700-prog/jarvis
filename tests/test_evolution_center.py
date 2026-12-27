"""Evolution Center: persistence + Hughes risk tiers + API surface."""
import importlib

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.evolution import EvolutionEngine, EvolutionRiskTier, tier_for_category


def test_tier_mapping_fail_closed():
    assert tier_for_category("preference") is EvolutionRiskTier.LOW
    assert tier_for_category("skill") is EvolutionRiskTier.MEDIUM
    assert tier_for_category("core_code") is EvolutionRiskTier.HIGH
    assert tier_for_category("whatever") is EvolutionRiskTier.HIGH


def test_high_tier_needs_owner_approval(tmp_path):
    eng = EvolutionEngine(store_path=str(tmp_path / "evo.json"))
    exp_id = eng.propose("改核心", 1.0, "patch", category="core_code",
                         proposer="bot-a")
    eng.benchmark(exp_id, 2.0)
    assert eng.approve(exp_id, "bot-b") is False
    assert eng.deploy(exp_id) is False
    assert eng.approve(exp_id, "hughes", owner_approved=True) is True
    assert eng.deploy(exp_id) is False  # 未演练不应用
    eng.rehearse(exp_id, [__import__("sys").executable, "-c", "pass"], ".")
    # 已演练仍走发布门待办：无建单口 fail-closed 不应用
    assert eng.deploy(exp_id) is False
    assert eng.get(exp_id).status.value == "APPROVED"
    eng._deploy_gate_creator = lambda exp: {"approval_id": "ap_center1"}
    assert eng.deploy(exp_id) is False  # 只建发布门待办
    out = eng.apply_deploy_gate_decision(
        exp_id, decision="approved", decided_by="hughes",
        approval_id="ap_center1")
    assert out["applied"] is True
    assert eng.rollback(exp_id) is True


def test_medium_needs_distinct_approver_and_persistence(tmp_path):
    store = str(tmp_path / "evo.json")
    eng = EvolutionEngine(store_path=store)
    exp_id = eng.propose("技能改进", 1.0, "skill v2", category="skill",
                         proposer="bot-a")
    eng.benchmark(exp_id, 1.5)
    assert eng.approve(exp_id, "bot-a") is False
    assert eng.approve(exp_id, "bot-b") is True
    # 重启读回同一账本
    eng2 = EvolutionEngine(store_path=store)
    rows = eng2.list_experiments()
    assert len(rows) == 1 and rows[0]["status"] == "APPROVED"
    assert rows[0]["tier"] == "medium"
    eng2.rehearse(exp_id, [__import__("sys").executable, "-c", "pass"], ".")
    assert eng2.deploy(exp_id) is True


def test_low_tier_auto_after_improvement(tmp_path):
    eng = EvolutionEngine(store_path=str(tmp_path / "evo.json"))
    exp_id = eng.propose("偏好", 1.0, "pref", category="preference")
    assert eng.approve(exp_id, "auto") is False  # 未基准
    eng.benchmark(exp_id, 0.5)
    assert eng.approve(exp_id, "auto") is False  # 未改进
    eng.benchmark(exp_id, 2.0)
    assert eng.approve(exp_id, "auto") is True
    assert eng.deploy(exp_id) is True


def test_api_admin_surface(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_EVOLUTION_STORE", str(tmp_path / "evo.json"))
    import src.gateway.evolution_api as api
    importlib.reload(api)
    # 测试内绕过管理员依赖（生产面仍 admin-gated）
    from src.gateway.policy import require_admin_principal
    app = FastAPI()
    app.include_router(api.router)
    app.dependency_overrides[require_admin_principal] = lambda: "admin"
    client = TestClient(app)
    r = client.post("/v1/evolution/experiments", json={
        "description": "d", "baseline_metric": 1.0,
        "proposed_change": "c", "category": "money", "proposer": "bot"})
    assert r.status_code == 200, r.text
    exp_id = r.json()["id"]
    assert r.json()["tier"] == "high"
    assert client.post(f"/v1/evolution/experiments/{exp_id}/benchmark",
                       json={"observed_metric": 2.0}).status_code == 200
    r = client.post(f"/v1/evolution/experiments/{exp_id}/approve",
                    json={"approver": "bot2"})
    assert r.json()["approved"] is False
    r = client.post(f"/v1/evolution/experiments/{exp_id}/approve",
                    json={"approver": "hughes", "owner_approved": True})
    assert r.json()["approved"] is True
    r = client.get("/v1/evolution/experiments")
    assert r.json()["total"] == 1 and r.json()["pending"] == 1
    assert client.get("/v1/evolution/experiments/nope/history").status_code == 404


def test_frontend_consumes_evolution_counts():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    island = (root / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    page = (root / "ui2-clean/index.html").read_text(encoding="utf-8") + (root / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # ci-i
    assert 't="进化中心"' in island
    assert "function opsEvolutionView()" in page
    assert page.count("A.opsEvolution()") == 1
    assert 'request("/v1/evolution/experiments")' in page
    assert "evolution:evo.text" in page
