"""Router-check 续批 c guards (20261226). docs/ROUTER-CHECK-20261226.md"""
import pytest

from src.ai.routing_quality import light_allowed, quality_status, record_outcome
from src.ai.tool_registry import ToolRegistry, ToolRouter


def test_outcome_flags_only_real_bool(tmp_path):
    p = str(tmp_path / "q.json")
    for bad in ("false", "true", 1, 0, None, ["x"]):
        with pytest.raises(ValueError):
            record_outcome("light", success=bad, path=p)
        with pytest.raises(ValueError):
            record_outcome("light", success=True, escalated=bad, path=p)
    r = record_outcome("light", success=False, escalated=True, path=p)
    assert r["light"] == {"successes": 0, "trials": 1, "escalated": 1}


def test_grade_domain_judged(tmp_path):
    p = str(tmp_path / "q.json")
    for bad in (["light"], "banana", "", None, 42):
        with pytest.raises(ValueError):
            record_outcome(bad, success=True, path=p)
    r = record_outcome(" LIGHT ", success=True, path=p)
    assert r["light"]["trials"] == 1 and r["hard"]["trials"] == 0
    r = record_outcome("pinned", success=True, path=p)
    assert r["hard"]["trials"] == 1


def test_savings_shape_judged(tmp_path):
    p = str(tmp_path / "q.json")
    for bad in (True, "1.5", float("nan"), float("inf"), ["x"], 1e30):
        with pytest.raises(ValueError):
            record_outcome("light", success=True,
                           estimated_savings_usd=bad, path=p)
    r = record_outcome("light", success=True,
                       estimated_savings_usd=-0.5, path=p)
    assert r["estimated_savings_usd"] == -0.5


def test_state_path_shape_judged(tmp_path):
    for bad in (["/tmp/x"], {"x": 1}, 42, "", "a\x00b"):
        with pytest.raises(ValueError):
            record_outcome("light", success=True, path=bad)
        with pytest.raises(ValueError):
            quality_status(path=bad)
    # documented fail-open chat contract unchanged
    assert light_allowed(path=["x"]) is True
    p = str(tmp_path / "q.json")
    record_outcome("light", success=True, path=p)
    assert quality_status(path=p)["light"]["trials"] == 1


def test_tool_router_registry_and_action_id_judged():
    for bad in (None, object(), "registry", ["x"]):
        with pytest.raises(ValueError):
            ToolRouter(bad)
    run = ToolRouter(ToolRegistry()).as_capability_executor()
    with pytest.raises(RuntimeError):
        run("nope", {}, action_id=["SECRET"])
