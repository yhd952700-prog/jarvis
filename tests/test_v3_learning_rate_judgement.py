"""V3 学习进化提前线：rate_judgement 唯一权威 + 进化守卫 + 前端真接。

差分依据：Beta 后验解析值（Beta(3,2) P(X>0.5)=0.6875 精确值、
均匀先验 0/0 区间 [0.025,0.975]）与判定语义，不抄实现。
"""

import pathlib

import pytest

from src.ai.evolution import EvolutionEngine, ExperimentStatus
from src.common.rate_judgement import judge_rate

ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestJudgeRate:
    def test_exact_beta_probability(self):
        r = judge_rate(2, 3, 0.5)
        assert r["prob_above_baseline"] == pytest.approx(0.6875, abs=1e-3)
        assert r["verdict"] == "insufficient"  # 小样本不冒充改进

    def test_no_data_uniform_interval(self):
        r = judge_rate(0, 0, 0.5)
        assert r["rate"] is None
        assert r["ci_low"] == pytest.approx(0.025, abs=2e-3)
        assert r["ci_high"] == pytest.approx(0.975, abs=2e-3)
        assert r["verdict"] == "insufficient"

    def test_clear_improvement(self):
        r = judge_rate(90, 100, 0.5)
        assert r["verdict"] == "improved"
        assert r["ci_low"] > 0.5

    def test_clear_regression(self):
        assert judge_rate(10, 100, 0.5)["verdict"] == "regressed"

    def test_coin_flip_inconclusive(self):
        assert judge_rate(50, 100, 0.5)["verdict"] == "inconclusive"

    def test_deterministic(self):
        assert judge_rate(37, 80, 0.4) == judge_rate(37, 80, 0.4)

    @pytest.mark.parametrize("s,n,b", [(-1, 10, 0.5), (11, 10, 0.5),
                                       (True, 10, 0.5), (5, 10, 1.5),
                                       (5, 10, float("nan")), (5.5, 10, 0.5)])
    def test_fail_closed(self, s, n, b):
        with pytest.raises(ValueError):
            judge_rate(s, n, b)


class TestEvolutionCountsGuard:
    def test_small_sample_cannot_approve_or_deploy(self):
        eng = EvolutionEngine()
        eid = eng.propose("learned skill v2", baseline_metric=0.5,
                          proposed_change="x")
        res = eng.benchmark_counts(eid, successes=2, trials=3)
        assert res["observed"] > 0.5  # 裸比较会放行
        assert res["improved"] is False  # 统计判定不放行
        assert eng.approve(eid, approver="alice") is False
        assert eng.deploy(eid) is False
        assert eng.get(eid).status == ExperimentStatus.RUNNING

    def test_significant_improvement_deploys(self):
        eng = EvolutionEngine()
        eid = eng.propose("learned skill v2", baseline_metric=0.5,
                          proposed_change="x")
        res = eng.benchmark_counts(eid, successes=90, trials=100)
        assert res["improved"] is True
        assert eng.approve(eid, approver="alice") is True
        eng.rehearse(eid, [__import__("sys").executable, "-c", "pass"], ".")
        assert eng.deploy(eid) is True
        assert eng.get(eid).status == ExperimentStatus.APPLIED


class TestFrontendConsume:
    def test_single_host_call_and_island_row(self):
        # ops 状态面在 host-settings chunk；adapter 定义在 index。
        for rel in ("ui2-clean/assets/host-settings.js",
                    "ui2-workbench/assets/host-settings.js"):
            html = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
            assert html.count("A.opsLearningStats()") == 1, rel
        index = (ROOT / "ui2-clean/index.html").read_text(
            encoding="utf-8", errors="replace")
        assert 'request("/v1/skills/learning-stats")' in index
        assert "opsLearningStats: opsLearningStats" in index
        island = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
            encoding="utf-8")
        assert 't="学习进化"' in island
        assert "learningState" in island


class TestLearningStatsEndpoint:
    def test_counts_and_judgement(self, tmp_path, monkeypatch):
        monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
        monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from src.gateway.skill_store import SkillStore
        from src.gateway.skills import router as skills_router
        from src.security import get_jwt_handler

        store = SkillStore()
        for i in range(18):
            store.create(name=f"learned-ok-{i}", description="d",
                         source="learned", content="x", enabled=True,
                         fmt="agentskills",
                         metadata={"origin": "skill_learn", "status": "approved"})
        for i in range(2):
            store.create(name=f"learned-no-{i}", description="d",
                         source="learned", content="x", enabled=False,
                         fmt="agentskills",
                         metadata={"origin": "skill_learn", "status": "rejected"})
        store.create(name="learned-pending", description="d", source="learned",
                     content="x", enabled=False, fmt="agentskills",
                     metadata={"origin": "skill_learn", "status": "draft"})
        token, _ = get_jwt_handler().create_token(
            subject="test-human", metadata={"kind": "human", "scope": "L0"})
        app = FastAPI()
        app.include_router(skills_router)
        with TestClient(app) as client:
            r = client.get("/v1/skills/learning-stats",
                           headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["learned_total"] == 21
        assert body["approved"] == 18 and body["rejected"] == 2
        assert body["pending"] == 1
        assert body["approval_judgement"]["verdict"] == "improved"
        assert "skills" not in body  # 只计数不摊名单
