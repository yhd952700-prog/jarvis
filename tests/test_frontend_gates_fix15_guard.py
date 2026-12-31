"""fix15: budget gate must fail closed in both directions.

check_budget only iterated budget keys: deleting a budget key (or
adding a measured item without a limit) silently unchecked that
metric while the gate stayed green. Every measured item must have
a budget limit, and the shipped budget must cover exactly the
measured set.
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


def test_measured_item_without_budget_fails_closed(monkeypatch):
    mod = _module()
    monkeypatch.setattr(mod, "measure_budget", lambda root=mod.ROOT: {
        "x_bytes": 999999, "_lazy_chunk_count": 1})
    failures = mod.check_budget(budget={})
    assert any("x_bytes" in f for f in failures), failures


def test_shipped_budget_covers_exactly_measured_set():
    mod = _module()
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    measured = mod.measure_budget(ROOT)
    assert {k for k in measured if not k.startswith("_")} == \
        {k for k in budget if not k.startswith("$")}
