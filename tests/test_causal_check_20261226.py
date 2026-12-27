"""causal-check guards: docs/CAUSAL-CHECK-20261226.md"""
import pytest

from src.common.scenario_sim import (
    ScenarioError, ScenarioOption, ScenarioResult, result_to_dict,
    simulate_scenarios,
)
from src.intelligence import IntelError
from src.intelligence import causal_world as cw

S = "space-a"


def test_scenario_name_is_identity_not_repr():
    for bad in (["evil"], 123, "a\nb", "x" * 129, {"n": 1}):
        with pytest.raises(ScenarioError):
            simulate_scenarios([ScenarioOption(bad, 10)], trials=10)
    [r] = simulate_scenarios(
        [ScenarioOption("  A  ", 10)], trials=10)
    assert r.name == "A"


def test_scenario_defect_one_and_overflow_fail_closed():
    [r] = simulate_scenarios(
        [ScenarioOption("a", 10, defect_rate=1.0)], trials=10)
    assert r.cost_p50 == 20.0
    for opt in (ScenarioOption("a", 10, volatility=1e308),
                ScenarioOption("a", 1e308, quantity=1e308),
                ScenarioOption("a", 10, lead_days=1e308,
                               lead_std_days=1e308)):
        with pytest.raises(ScenarioError):
            simulate_scenarios([opt], trials=10, deadline_days=5)


def test_scenario_options_and_seed_bounded():
    with pytest.raises(ScenarioError):
        simulate_scenarios(
            [ScenarioOption(f"o{i}", 10) for i in range(65)],
            trials=10)
    with pytest.raises(ScenarioError):
        simulate_scenarios([ScenarioOption("a", 10)], trials=10,
                           seed=2 ** 63)


def test_scenario_ties_split_cheapest():
    rs = simulate_scenarios(
        [ScenarioOption("a", 10), ScenarioOption("b", 10)],
        trials=100)
    assert [r.prob_cheapest for r in rs] == [0.5, 0.5]


def test_result_to_dict_judges_shape():
    good = ScenarioResult("a", 1.0, 2.0, 3.0, 2.0, 0.5, None, 0.5)
    assert result_to_dict(good)["name"] == "a"
    for bad in (ScenarioResult(["x"], 1, 2, 3, 2, 0.5, None, 0.5),
                ScenarioResult("a", float("nan"), 2, 3, 2, 0.5,
                               None, 0.5),
                ScenarioResult("a", 1, 2, 3, 2, 5, None, 0.5),
                ScenarioResult("a", 3, 2, 1, 2, 0.5, None, 0.5),
                "nope"):
        with pytest.raises(ScenarioError):
            result_to_dict(bad)


def test_causal_verdict_garbage_fail_closed(monkeypatch):
    def fake(method, envelope, params, errors):
        if params.get("phase") == "causal_final":
            return {"action": "verdict", "identifiable": "false",
                    "reasons": "oops", "library_trigger": ["x"]}
        return {"action": "proceed"}
    monkeypatch.setattr(cw, "_judge_raw", fake, raising=False)
    monkeypatch.setattr(cw, "_judge", fake)
    with pytest.raises(IntelError):
        cw.causal_check(S, edges=[["a", "b"]], treatment="a",
                        outcome="b", confounders_declared=True,
                        sample_count=100, refutation_done=True)


def test_sandbox_verdict_and_state_bits_garbage(monkeypatch):
    def fake(method, envelope, params, errors):
        phase = params.get("phase")
        if phase == "initial_entry":
            return {"action": "proceed", "state_bits": []}
        if phase == "sandbox_final":
            return {"action": "verdict", "kind": ["k"],
                    "is_world_model": "false"}
        return {"action": "proceed"}
    monkeypatch.setattr(cw, "_judge", fake)
    with pytest.raises(IntelError):
        cw.state_sandbox(S, initial={"cash": 5}, transitions=[])


def test_space_identity_normalised():
    out = cw.state_sandbox(" sp ", initial={"cash": 5},
                           transitions=[])
    assert out["space_id"] == "sp"
