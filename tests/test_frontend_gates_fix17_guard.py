"""fix17: budget limits must be registered non-negative ints.

perf-budget.json is an in-repo file and Python json accepts
NaN/Infinity: a NaN limit printed FAIL but never entered failures
(value > nan is False), so the gate still passed; Infinity always
passed; a string limit crashed the gate with TypeError; deleting
the $comment reason registration also stayed green. validate_budget
fail-closes all of these, mirroring validate_manifest (fix16).
"""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _check(mod, monkeypatch, budget):
    monkeypatch.setattr(mod, "measure_budget", lambda root=mod.ROOT: {
        "x_bytes": 999999, "_lazy_chunk_count": 1})
    return mod.check_budget(budget=budget)


def test_relaxed_or_invalid_limits_fail_closed(monkeypatch):
    mod = _module()
    for limit in (float("nan"), float("inf"), -1, 1.5, True, "5", None):
        failures = _check(mod, monkeypatch,
                          {"$comment": "登记", "x_bytes": limit})
        assert any("x_bytes" in f for f in failures), (limit, failures)
    # Missing/blank reason registration and unknown $ keys also fail.
    assert _check(mod, monkeypatch, {"x_bytes": 1000000})
    assert _check(mod, monkeypatch,
                  {"$comment": "  ", "x_bytes": 1000000})
    assert _check(mod, monkeypatch,
                  {"$comment": "登记", "$x_bytes": 1, "x_bytes": 1000000})
    assert mod.validate_budget([1, 2])


def test_valid_budget_and_shipped_budget_pass(monkeypatch):
    mod = _module()
    assert _check(mod, monkeypatch,
                  {"$comment": "登记", "x_bytes": 1000000}) == []
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    assert mod.validate_budget(budget) == []
