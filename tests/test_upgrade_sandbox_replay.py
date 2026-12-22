"""自升级沙盒演练门 + 决策回放哈希链（V3-V10 下一档 C）。"""
import importlib
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.evolution import EvolutionEngine

ROOT = Path(__file__).resolve().parent.parent
PASS = [sys.executable, "-c", "pass"]
FAIL = [sys.executable, "-c", "raise SystemExit(3)"]


def _approved(tmp_path, category="skill"):
    eng = EvolutionEngine(store_path=str(tmp_path / "evo.json"))
    eid = eng.propose("改技能", 1.0, "v2", category=category, proposer="bot-a")
    eng.benchmark(eid, 2.0)
    assert eng.approve(eid, "bot-b", owner_approved=True) is True
    return eng, eid


def test_medium_deploy_blocked_until_rehearsal_passes(tmp_path):
    eng, eid = _approved(tmp_path)
    assert eng.deploy(eid) is False
    res = eng.rehearse(eid, FAIL, str(tmp_path))
    assert res["passed"] is False and res["returncode"] == 3
    assert eng.deploy(eid) is False
    res = eng.rehearse(eid, PASS, str(tmp_path))
    assert res["passed"] is True
    assert eng.deploy(eid) is True
    assert eng.rollback(eid) is True


def test_low_tier_exempt_from_rehearsal(tmp_path):
    eng, eid = _approved(tmp_path, category="preference")
    assert eng.deploy(eid) is True


def test_replay_verifies_chain_and_state(tmp_path):
    eng, eid = _approved(tmp_path)
    eng.rehearse(eid, PASS, str(tmp_path))
    assert eng.deploy(eid) is True
    rep = eng.replay(eid)
    assert rep["ok"] is True and rep["legacy"] is False
    assert rep["state"]["status"] == "APPLIED"
    assert rep["state"]["approver"] == "bot-b"
    assert rep["state"]["rehearsed"] is True
    rows = eng.list_experiments()
    assert rows[0]["rehearsed"] is True and rows[0]["replay_ok"] is True


def test_replay_detects_tamper(tmp_path):
    eng, eid = _approved(tmp_path)
    eng.get(eid).history[1]["observed_metric"] = 999.0
    rep = eng.replay(eid)
    assert rep["ok"] is False and rep["broken_at"] == 1


def test_replay_legacy_history_not_claimed_verified(tmp_path):
    eng, eid = _approved(tmp_path)
    for rec in eng.get(eid).history:
        rec.pop("hash", None)
    rep = eng.replay(eid)
    assert rep["ok"] is False and rep["legacy"] is True


def test_api_rehearse_replay_and_counts(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_EVOLUTION_STORE", str(tmp_path / "evo.json"))
    import src.gateway.evolution_api as api
    importlib.reload(api)
    from src.gateway.policy import require_admin_principal
    app = FastAPI()
    app.include_router(api.router)
    app.dependency_overrides[require_admin_principal] = lambda: "admin"
    client = TestClient(app)
    r = client.post("/v1/evolution/experiments", json={
        "description": "d", "baseline_metric": 1.0, "proposed_change": "c",
        "category": "skill", "proposer": "bot-a"})
    eid = r.json()["id"]
    client.post(f"/v1/evolution/experiments/{eid}/benchmark",
                json={"observed_metric": 2.0})
    client.post(f"/v1/evolution/experiments/{eid}/approve",
                json={"approver": "bot-b"})
    r = client.post(f"/v1/evolution/experiments/{eid}/deploy")
    assert r.json()["deployed"] is False
    r = client.post(f"/v1/evolution/experiments/{eid}/rehearse",
                    json={"command": PASS, "cwd": str(tmp_path)})
    assert r.status_code == 200 and r.json()["passed"] is True
    r = client.post(f"/v1/evolution/experiments/{eid}/deploy")
    assert r.json()["deployed"] is True
    r = client.get(f"/v1/evolution/experiments/{eid}/replay")
    assert r.json()["ok"] is True
    r = client.get("/v1/evolution/experiments")
    assert r.json()["rehearsed"] == 1 and r.json()["replay_ok"] == 1


def test_frontend_consumes_rehearsal_replay_counts():
    # ops 状态面已抽到 host-settings 懒加载 chunk（唯一权威），
    # adapter 定义仍在 index；双入口 chunk 逐字同步。
    for rel in ("ui2-clean/assets/host-settings.js",
                "ui2-workbench/assets/host-settings.js"):
        html = (ROOT / rel).read_text(encoding="utf-8")
        assert "沙盒演练通过" in html, rel
        assert "决策回放验真" in html, rel
        assert html.count("A.opsEvolution()") == 1, rel
    index = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "opsEvolution: opsEvolution" in index
