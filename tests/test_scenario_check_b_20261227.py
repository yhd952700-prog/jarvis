"""scenario-check-b 20261227 guard: residual surfaces.

Evil subclasses (int/float/str/option) bypassed trials cap (1e9
trials OOM), spoofed option identity and echoed secret repr;
concurrent twin adds lost 9/10 rows; gateway reported 422 after
a successful twin write when only the summary read failed.
"""
import threading
import time

import pytest

from src.ai import decision_twin as dt
from src.common.scenario_sim import (
    ScenarioError, ScenarioOption, simulate_scenarios)


class EvilInt(int):
    def __lt__(self, other):
        return False

    def __gt__(self, other):
        return False


class EvilFloat(float):
    def __repr__(self):
        return "SECRET_REPR_XYZ"

    def __float__(self):
        return 999.0


class EvilStr(str):
    def strip(self):
        return "same"


def test_evil_trials_seed_rejected(monkeypatch):
    # Cap bypass must be refused before sampling; sentinel proves
    # the old code reached the sampler with 200001 trials.
    import src.common.scenario_sim as sim

    def sentinel(*a, **k):
        raise AssertionError("reached sampler")

    monkeypatch.setattr(sim, "percentile", sentinel)
    opt = [ScenarioOption("a", 1.0)]
    for kwargs in ({"trials": EvilInt(200_001)},
                   {"trials": EvilInt(0)},
                   {"trials": 10, "seed": EvilInt(-1)},
                   {"trials": 10, "deadline_days": EvilFloat(1.0)}):
        with pytest.raises(ScenarioError):
            simulate_scenarios(opt, **kwargs)


def test_evil_number_and_name_rejected_no_echo():
    with pytest.raises(ScenarioError) as exc:
        simulate_scenarios(
            [ScenarioOption("a", EvilFloat(float("inf")))], trials=10)
    assert "SECRET_REPR_XYZ" not in str(exc.value)
    with pytest.raises(ScenarioError):
        simulate_scenarios(
            [ScenarioOption("a", EvilFloat(1.0))], trials=10)
    with pytest.raises(ScenarioError):
        simulate_scenarios(
            [ScenarioOption(EvilStr("a"), 1.0),
             ScenarioOption("same", 2.0)], trials=10)


def test_evil_option_subclass_rejected():
    class EvilOpt(ScenarioOption):
        pass

    with pytest.raises(ScenarioError):
        simulate_scenarios([EvilOpt("a", 1.0)], trials=10)
    # legal path unchanged
    [r] = simulate_scenarios([ScenarioOption("a", 1.0)], trials=10)
    assert r.cost_p50 == 1.0


class _Entry:
    def __init__(self, value):
        self.value = value


class _Kernel:
    def __init__(self):
        self.rows = []

    def recall(self, *a, **k):
        snap = list(self.rows)
        time.sleep(0.02)
        return _Entry(snap)

    def store(self, key, rows, **k):
        self.rows = list(rows)

    def delete_by_key(self, *a, **k):
        self.rows = []


def test_concurrent_twin_adds_all_kept(monkeypatch):
    monkeypatch.setattr(
        dt, "_judge", lambda *a, **k: {"ok": True, "reason": None})
    kernel = _Kernel()
    threads = [threading.Thread(
        target=lambda i=i: dt.add_entry(
            "boundary", f"text{i}", consent=True, kernel=kernel))
        for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r["text"] for r in kernel.rows) == \
        [f"text{i}" for i in range(10)]


def test_gateway_write_success_not_422_on_summary_failure(monkeypatch):
    from src.gateway import simulation_api as api

    monkeypatch.setattr(
        api.decision_twin, "add_entry",
        lambda *a, **k: {"id": "x", "kind": "boundary", "text": "t"})
    monkeypatch.setattr(
        api.decision_twin, "delete_entry", lambda *a, **k: True)

    def bad_summary(**k):
        raise api.decision_twin.DecisionTwinError("summary down")

    monkeypatch.setattr(api.decision_twin, "summary", bad_summary)
    added = api.twin_add(
        api.TwinEntryBody(kind="boundary", text="t", consent=True))
    assert added["entry"]["id"] == "x"
    assert added["summary"] is None
    deleted = api.twin_delete("x")
    assert deleted["deleted"] == "x"
    assert deleted["summary"] is None


def test_gateway_twin_snapshot_consistent(monkeypatch):
    from src.gateway import simulation_api as api

    rows = [{"id": "x", "kind": "boundary", "text": "t"}]
    monkeypatch.setattr(
        api.decision_twin, "snapshot",
        lambda **k: {"summary": {"total": 1, "counts": {
            "decision_style": 0, "relationship": 0, "boundary": 1},
            "consent_required": True}, "entries": rows},
        raising=False)
    out = api.twin(space_id=None)
    assert out["summary"]["total"] == len(out["entries"]) == 1
