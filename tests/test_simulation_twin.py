"""V3-V10 下一档 D：推演模拟+决策风格关系图差分测试。"""
import pytest

from src.ai import decision_twin
from src.common.scenario_sim import (
    ScenarioError, ScenarioOption, simulate_scenarios,
)
from src.kernels.memory import MemoryKernel


def test_locked_price_exact():
    [r] = simulate_scenarios(
        [ScenarioOption("A", unit_cost=2.0, quantity=100, fixed_cost=50)],
        trials=1000)
    assert r.cost_p10 == r.cost_p50 == r.cost_p90 == 250.0
    assert r.prob_cheapest == 1.0 and r.risk_spread == 0.0
    assert r.prob_on_time is None


def test_deterministic_seed_and_risk_order():
    opts = [ScenarioOption("稳", unit_cost=2.0, quantity=100,
                           volatility=0.02),
            ScenarioOption("险", unit_cost=2.0, quantity=100,
                           volatility=0.30, defect_rate=0.1)]
    a = simulate_scenarios(opts, trials=5000, seed=7)
    b = simulate_scenarios(opts, trials=5000, seed=7)
    assert a == b  # 同 seed 逐字可复现
    assert a[1].risk_spread > a[0].risk_spread
    assert a[1].cost_mean > a[0].cost_mean  # 次品返工抬均值
    assert abs(sum(r.prob_cheapest for r in a) - 1.0) < 1e-9


def test_on_time_probability():
    [r] = simulate_scenarios(
        [ScenarioOption("A", unit_cost=1.0, lead_days=10,
                        lead_std_days=2)],
        trials=8000, deadline_days=10)
    assert 0.4 < r.prob_on_time < 0.6


@pytest.mark.parametrize("opts,kw", [
    ([], {}),
    ([ScenarioOption("A", 1), ScenarioOption("A", 2)], {}),
    ([ScenarioOption("A", -1)], {}),
    ([ScenarioOption("A", float("nan"))], {}),
    ([ScenarioOption("A", 1, defect_rate=1.5)], {}),
    ([ScenarioOption("A", True)], {}),
    ([ScenarioOption("A", 1)], {"trials": 0}),
    ([ScenarioOption("A", 1)], {"trials": 10 ** 9}),
    ([ScenarioOption("", 1)], {}),
])
def test_fail_closed(opts, kw):
    with pytest.raises(ScenarioError):
        simulate_scenarios(opts, **kw)


@pytest.fixture()
def kernel(tmp_path):
    return MemoryKernel(db_path=str(tmp_path / "mem.db"))


def test_twin_consent_gate(kernel):
    with pytest.raises(decision_twin.DecisionTwinError):
        decision_twin.add_entry("decision_style", "先看风险",
                                kernel=kernel, space_id="s1")
    assert decision_twin.list_entries(kernel=kernel, space_id="s1") == []


def test_twin_add_list_delete_space_isolation(kernel):
    row = decision_twin.add_entry(
        "relationship", "供应商甲最重要", consent=True,
        kernel=kernel, space_id="s1")
    decision_twin.add_entry(
        "boundary", "不碰合同", consent=True,
        kernel=kernel, space_id="s1")
    assert decision_twin.summary(kernel=kernel, space_id="s1") == {
        "total": 2,
        "counts": {"decision_style": 0, "relationship": 1, "boundary": 1},
        "consent_required": True}
    # 跨 Space 不可见
    assert decision_twin.list_entries(kernel=kernel, space_id="s2") == []
    assert decision_twin.delete_entry(row["id"], kernel=kernel,
                                      space_id="s1") is True
    assert decision_twin.delete_entry(row["id"], kernel=kernel,
                                      space_id="s1") is False
    assert decision_twin.clear_entries(kernel=kernel, space_id="s1") == 1
    assert decision_twin.list_entries(kernel=kernel, space_id="s1") == []


def test_twin_bad_kind(kernel):
    with pytest.raises(decision_twin.DecisionTwinError):
        decision_twin.add_entry("secret", "x", consent=True,
                                kernel=kernel, space_id="s1")


def test_api_simulate_and_twin(monkeypatch, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway import simulation_api
    from src.gateway.policy import require_admin_principal

    kernel = MemoryKernel(db_path=str(tmp_path / "mem.db"))
    monkeypatch.setattr(decision_twin, "get_memory_kernel",
                        lambda: kernel)
    app = FastAPI()
    app.include_router(simulation_api.router)
    app.dependency_overrides[require_admin_principal] = lambda: object()
    client = TestClient(app)

    r = client.post("/v1/simulation/scenarios", json={
        "options": [{"name": "甲", "unit_cost": 2, "quantity": 100},
                    {"name": "乙", "unit_cost": 3, "quantity": 100}],
        "trials": 1000})
    assert r.status_code == 200
    assert r.json()["cheapest_median"] == "甲"

    r = client.post("/v1/simulation/twin/entries", json={
        "kind": "decision_style", "text": "先看风险", "space_id": "s1"})
    assert r.status_code == 422  # 无 consent 拒绝
    r = client.post("/v1/simulation/twin/entries", json={
        "kind": "decision_style", "text": "先看风险", "consent": True,
        "space_id": "s1"})
    assert r.status_code == 200
    entry_id = r.json()["entry"]["id"]
    r = client.get("/v1/simulation/twin", params={"space_id": "s1"})
    assert r.json()["summary"]["total"] == 1
    r = client.delete(f"/v1/simulation/twin/entries/{entry_id}",
                      params={"space_id": "s1"})
    assert r.status_code == 200
    r = client.get("/v1/simulation/twin", params={"space_id": "s1"})
    assert r.json()["summary"]["total"] == 0
