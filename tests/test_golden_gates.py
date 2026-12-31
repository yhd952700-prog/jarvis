"""黄金任务回归三门差分测试（分片 C，Hughes 2026-12-19）。

判定唯一权威是分片 A 的 golden_regression；本文件以注入的 A 返回值
形状验证适配层映射 + evolution deploy / selfupgrade / 换模型·技能
三道门的阻断、放行、无基线口径。无基线绝不编通过。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException

from src.ai.evolution import EvolutionEngine, ExperimentStatus
from src.evaluation.golden_gate import check_golden_gate, normalize_status
from src.gateway.golden_gate_http import enforce_golden_gate
from src.selfupgrade import gates as upgrade_gates

BLOCKED = {"baseline_set": True, "blocked": True,
           "last_run": {"passed": False, "score": 0.4},
           "detail": "分数 0.40 低于基线 0.80"}
PASSED = {"baseline_set": True, "blocked": False,
          "last_run": {"passed": True, "score": 0.85}}
NO_BASELINE = {"baseline_set": False, "state": "no_baseline"}
BASELINE_NO_PASS = {"baseline_set": True, "blocked": False, "last_run": None}


def _provider(payload):
    return lambda: payload


# --- 适配层映射 -----------------------------------------------------------
def test_adapter_blocked_and_passed():
    assert check_golden_gate(status_provider=_provider(BLOCKED)).allowed is False
    d = check_golden_gate(status_provider=_provider(PASSED))
    assert d.allowed is True and d.state == "passed"


def test_adapter_no_baseline_allows_but_registers_unverified():
    d = check_golden_gate(status_provider=_provider(NO_BASELINE))
    assert d.allowed is True and d.state == "no_baseline"
    assert "未验" in d.reason or "未设" in d.reason


def test_adapter_baseline_without_recent_pass_fails_closed():
    d = check_golden_gate(status_provider=_provider(BASELINE_NO_PASS))
    assert d.allowed is False and d.state == "blocked"


def test_adapter_unknown_shape_and_bool_and_error_fail_closed():
    assert normalize_status({}).allowed is False
    assert normalize_status(False).allowed is False
    assert normalize_status(True).allowed is True

    def boom():
        raise RuntimeError("ledger corrupt")

    d = check_golden_gate(status_provider=boom)
    assert d.allowed is False and d.state == "unknown"


def test_adapter_maps_a_status_shape():
    # A 实际 status() 形状（c52a18fd GoldenRegression.status）。
    a_no_baseline = {"cases": 8, "baseline_score": None, "last_score": None,
                     "blocked": True, "reasons": ["no_baseline"]}
    d = check_golden_gate(status_provider=_provider(a_no_baseline))
    assert d.allowed is True and d.state == "no_baseline"
    a_blocked = {"baseline_score": 0.8, "last_score": 0.4, "blocked": True,
                 "last_run_at": 1.0,
                 "reasons": ["regression: score 0.4000 < baseline 0.8000"]}
    d = check_golden_gate(status_provider=_provider(a_blocked))
    assert d.allowed is False and "regression" in d.reason
    a_passed = {"baseline_score": 0.8, "last_score": 0.85, "blocked": False,
                "last_run_at": 1.0, "reasons": []}
    d = check_golden_gate(status_provider=_provider(a_passed))
    assert d.allowed is True and d.state == "passed"
    a_no_run = {"baseline_score": 0.8, "last_score": None, "blocked": True,
                "last_run_at": None, "reasons": []}
    assert check_golden_gate(status_provider=_provider(a_no_run)).allowed is False


def test_adapter_missing_module_is_no_baseline_not_passed():
    # A 未合并时生产路径：放行但 state=no_baseline，绝不冒充 passed。
    # 若 A 已合并且本机无基线，同样应为 no_baseline；已设基线则以实盘为准。
    d = check_golden_gate("test")
    assert d.state in ("no_baseline", "passed", "blocked", "unknown")
    if d.state == "no_baseline":
        assert d.allowed is True and d.baseline_set is False


# --- 门 1：evolution deploy ------------------------------------------------
def _approved_engine(provider):
    eng = EvolutionEngine(golden_status_provider=provider)
    eid = eng.propose("t", 0.5, "change", category="skill", proposer="a")
    eng.benchmark(eid, 0.9)
    assert eng.approve(eid, "b") is True
    # 非低风险 deploy 另有沙盒演练门（integration 升级沙盒线）；
    # 本组测只验黄金门，演练置为已通过，不弱化任一门。
    eng.get(eid).rehearsal = {"passed": True}
    return eng, eid


def test_evolution_deploy_blocked_by_golden_regression():
    eng, eid = _approved_engine(_provider(BLOCKED))
    assert eng.deploy(eid) is False
    assert eng.get(eid).status is ExperimentStatus.APPROVED
    last = eng.history(eid)[-1]
    assert last["event"] == "deploy_rejected"
    assert last["reason"] == "golden_regression_blocked"
    assert "0.40" in last["golden_gate"]["reason"]


def test_evolution_deploy_allowed_when_golden_passed():
    eng, eid = _approved_engine(_provider(PASSED))
    assert eng.deploy(eid) is True
    deployed = [h for h in eng.history(eid) if h["event"] == "deployed"][0]
    assert deployed["golden_gate"]["state"] == "passed"


def test_evolution_deploy_no_baseline_allows_and_registers_unverified():
    eng, eid = _approved_engine(_provider(NO_BASELINE))
    assert eng.deploy(eid) is True
    deployed = [h for h in eng.history(eid) if h["event"] == "deployed"][0]
    assert deployed["golden_gate"]["state"] == "no_baseline"


# --- 门 2：selfupgrade ------------------------------------------------------
def test_selfupgrade_golden_gate_blocked_fails_and_stops(tmp_path: Path):
    results = upgrade_gates.run_gates(
        tmp_path, golden_status_provider=_provider(BLOCKED))
    assert len(results) == 1  # blocked 立即停，后续门禁不跑
    assert results[0].name == upgrade_gates.GOLDEN_GATE_NAME
    assert results[0].status == "fail" and results[0].exit_code == 1


def test_selfupgrade_golden_gate_no_baseline_is_skip_not_pass():
    r = upgrade_gates.check_golden_regression_gate(_provider(NO_BASELINE))
    assert r.status == "not_verified" and r.exit_code is None
    assert "skip" in r.output_tail


def test_selfupgrade_golden_gate_passed():
    r = upgrade_gates.check_golden_regression_gate(_provider(PASSED))
    assert r.status == "pass" and r.exit_code == 0


def test_selfupgrade_only_filter_excludes_golden_gate(tmp_path: Path):
    results = upgrade_gates.run_gates(
        tmp_path, only=["前端类型检查"],
        golden_status_provider=_provider(BLOCKED))
    assert [r.name for r in results] == ["前端类型检查"]


# --- 门 3：换模型 / 技能启用 / 草稿批准（HTTP 映射） ------------------------
def test_http_gate_blocked_raises_409_with_reason():
    with pytest.raises(HTTPException) as exc:
        enforce_golden_gate("换全局默认模型", status_provider=_provider(BLOCKED))
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "golden_regression_blocked"
    assert "0.40" in exc.value.detail["message"]


def test_http_gate_no_baseline_and_passed_allow():
    assert enforce_golden_gate(
        "启用技能", status_provider=_provider(NO_BASELINE)).state == "no_baseline"
    assert enforce_golden_gate(
        "批准技能草稿", status_provider=_provider(PASSED)).state == "passed"


def test_model_and_skill_entrypoints_wired():
    # 生产入口真接点存在性（防接线被误删）：全局默认/员工绑定/技能启用/草稿批准。
    root = Path(__file__).resolve().parents[1]
    model_src = (root / "src/gateway/model_hub_api.py").read_text(encoding="utf-8")
    skills_src = (root / "src/gateway/skills.py").read_text(encoding="utf-8")
    assert 'enforce_golden_gate("换全局默认模型")' in model_src
    assert 'enforce_golden_gate("换员工模型绑定")' in model_src
    assert 'enforce_golden_gate("启用技能")' in skills_src
    assert 'enforce_golden_gate("批准技能草稿")' in skills_src


# --- 真阻断开关（默认关；开时无基线三门真阻断） ---------------------------
def test_enforce_off_no_baseline_still_allows(monkeypatch):
    monkeypatch.delenv("JARVIS_GOLDEN_GATE_ENFORCE", raising=False)
    d = check_golden_gate(status_provider=_provider(NO_BASELINE))
    assert d.allowed is True and d.state == "no_baseline"


def test_enforce_on_no_baseline_blocks_all_three_gates(monkeypatch):
    monkeypatch.setenv("JARVIS_GOLDEN_GATE_ENFORCE", "1")
    d = check_golden_gate(status_provider=_provider(NO_BASELINE))
    assert d.allowed is False and d.state == "no_baseline" and d.blocked
    with pytest.raises(HTTPException) as ei:
        enforce_golden_gate("换模型", status_provider=_provider(NO_BASELINE))
    assert ei.value.status_code == 409
    r = upgrade_gates.check_golden_regression_gate(
        status_provider=_provider(NO_BASELINE))
    assert r.status == "fail"


def test_enforce_on_passed_still_allows(monkeypatch):
    monkeypatch.setenv("JARVIS_GOLDEN_GATE_ENFORCE", "1")
    d = check_golden_gate(status_provider=_provider(PASSED))
    assert d.allowed is True and d.state == "passed"
