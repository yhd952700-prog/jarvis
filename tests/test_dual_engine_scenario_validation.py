"""Scenario validation judgement: TS sole authority (dual139 A)."""
from __future__ import annotations

import pytest

from src.common.scenario_sim import (
    ScenarioError,
    ScenarioOption,
    simulate_scenarios,
)
from src.dual_engine import scenario_validation as contract


def _opt(**kw):
    base = dict(name="A", unit_cost=10.0, quantity=2.0)
    base.update(kw)
    return ScenarioOption(**base)


def test_contract_methods_and_envelope():
    assert frozenset({"validate"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_valid_scenario_runs():
    [r] = simulate_scenarios([_opt()], trials=100, seed=7)
    assert r.name == "A"
    assert r.cost_p50 == 20.0


def test_header_rejections():
    with pytest.raises(ScenarioError, match="抽样次数"):
        simulate_scenarios([_opt()], trials=0)
    with pytest.raises(ScenarioError, match="抽样次数"):
        simulate_scenarios([_opt()], trials=True)
    with pytest.raises(ScenarioError, match="seed"):
        simulate_scenarios([_opt()], seed=-1)
    with pytest.raises(ScenarioError, match="交期期限"):
        simulate_scenarios([_opt()], deadline_days=-1)
    with pytest.raises(ScenarioError, match="方案不是序列"):
        simulate_scenarios("nope")
    with pytest.raises(ScenarioError, match="至少给一个方案"):
        simulate_scenarios([])
    with pytest.raises(ScenarioError, match="方案名不能重复"):
        simulate_scenarios([_opt(), _opt()])


def test_option_rejections():
    with pytest.raises(ScenarioError, match="方案不是 ScenarioOption"):
        simulate_scenarios([{"name": "A"}])
    with pytest.raises(ScenarioError, match="方案名须为有界单行文字"):
        simulate_scenarios([_opt(name="  ")])
    with pytest.raises(ScenarioError, match="次品率不能大于 1"):
        simulate_scenarios([_opt(defect_rate=1.5)])
    with pytest.raises(ScenarioError, match="数量必须为正"):
        simulate_scenarios([_opt(quantity=0)])
    with pytest.raises(ScenarioError, match="单价不是数值"):
        simulate_scenarios([_opt(unit_cost="x")])
    with pytest.raises(ScenarioError, match="单价不能小于"):
        simulate_scenarios([_opt(unit_cost=-1)])
    with pytest.raises(ScenarioError, match="价格波动不是有限数"):
        simulate_scenarios([_opt(volatility=float("inf"))])


def test_name_stripped_and_numbers_coerced():
    [r] = simulate_scenarios(
        [_opt(name="  B  ", unit_cost=3, quantity=2)], trials=50, seed=1)
    assert r.name == "B"
    assert r.cost_p50 == 6.0
