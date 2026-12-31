"""Scenario-check 20261227 guards: dual scenario adapters + verdict refill.

Probe-proved: container space repr (secret included) into the IPC
envelope, unhashable/unknown method crash/echo, bare-string params
crash, secret params riding, non-mapping response crash, container
error repr echo, transport/sidecar exception echo, garbage envelope
touching the sidecar, non-mapping outcome crash, a tampered
validation verdict ``ok`` running a simulation the steps refused
(step -1/bool/str wrap/crash), and a tampered defaults verdict
crashing, echoing, or faking basis (``"false"``) / note / counts.
"""
from __future__ import annotations

import pytest

from src.dual_engine import scenario_defaults as defaults
from src.dual_engine import scenario_validation as validation

SECRET = "SECRETXYZ"
CORES = [
    (validation, "validate", "ScenarioValidationCoreError"),
    (defaults, "defaults", "ScenarioDefaultsCoreError"),
]


def test_envelope_and_build_judged():
    for core, method, _name in CORES:
        with pytest.raises(Exception) as exc:
            core.envelope_space_id({"api_key": SECRET})
        assert SECRET not in str(exc.value)
        with pytest.raises(Exception):
            core.envelope_space_id("x" * 100000)
        assert core.envelope_space_id("") == "global_legacy"
        assert core.envelope_space_id(" sp ") == "sp"
        with pytest.raises(Exception) as exc:
            core.build_request([method], "global_legacy", {})
        assert SECRET not in str(exc.value)
        with pytest.raises(Exception) as exc:
            core.build_request("nope" + SECRET, "global_legacy", {})
        assert SECRET not in str(exc.value)
        with pytest.raises(Exception):
            core.build_request(method, "global_legacy", "abc")
        req = core.build_request(
            method, "global_legacy",
            {"api_key": SECRET, "steps": [{"code": "ok"}]})
        assert SECRET not in repr(req)
        assert req["params"]["steps"] == [{"code": "ok"}]
        with pytest.raises(Exception):
            core.build_request(method, "x" * 100000, {})


def test_unwrap_and_transport_judged():
    for core, method, name in CORES:
        with pytest.raises(Exception):
            core.unwrap_response("nope")
        with pytest.raises(Exception) as exc:
            core.unwrap_response({"ok": False, "error": {
                "name": {"api_key": SECRET},
                "message": {"x": SECRET},
                "reason": {"y": SECRET},
                "params": {"api_key": SECRET}}})
        assert SECRET not in str(exc.value)
        assert SECRET not in repr(getattr(exc.value, "params", {}))
        with pytest.raises(Exception) as exc:
            core.unwrap_response({"ok": False, "error": {
                "name": name, "reason": "space_mismatch",
                "message": "m" + SECRET,
                "params": {"api_key": SECRET}}})
        assert getattr(exc.value, "reason", None) == "space_mismatch"
        assert SECRET not in str(exc.value)
        assert SECRET not in repr(getattr(exc.value, "params", {}))

        def boom(request):
            raise RuntimeError("down " + SECRET)

        client = core.ScenarioValidationClient(boom) \
            if core is validation else core.ScenarioDefaultsClient(boom)
        with pytest.raises(Exception) as exc:
            client.call(method, "global_legacy", {})
        assert SECRET not in str(exc.value)


def test_sidecar_garbage_never_touches():
    for core, method, _name in CORES:
        called = []

        class Sidecar:
            def call(self, *args, **kwargs):
                called.append(args)
                return {"outcome": {"outcome": "ok"}}

        transport = core.sidecar_transport(Sidecar())
        with pytest.raises(Exception) as exc:
            transport({"space_id": {"api_key": SECRET},
                       "method": [method], "params": "abc"})
        assert SECRET not in str(exc.value)
        assert called == []

        class BadOutcome:
            def call(self, *args, **kwargs):
                return "nope"

        with pytest.raises(Exception):
            core.sidecar_transport(BadOutcome())(
                {"space_id": "global_legacy", "method": method,
                 "params": {}})

        class Down:
            def call(self, *args, **kwargs):
                raise RuntimeError("down " + SECRET)

        with pytest.raises(Exception) as exc:
            core.sidecar_transport(Down())(
                {"space_id": "global_legacy", "method": method,
                 "params": {}})
        assert SECRET not in str(exc.value)


def test_validation_verdict_refill_judged(monkeypatch):
    import src.common.scenario_sim as sim

    option = sim.ScenarioOption(name="A", unit_cost=1.0)
    for verdict in (
            "nope",
            {"outcome": "ok"},  # steps refused (trials=0): fake ok
            {"outcome": "invalid", "step": -1,
             "code": "trials_invalid", "field": "trials"},
            {"outcome": "invalid", "step": True, "code": "x"},
            {"outcome": "invalid", "step": "0", "code": "x"},
            {"outcome": "invalid", "step": 0, "code": "ok"},
            {"outcome": "invalid", "step": 0,
             "code": "trials_invalid", "field": "seed"},
            {"outcome": "ok", "api_key": SECRET},
    ):
        monkeypatch.setattr(
            sim, "_scenario_judge",
            lambda steps, verdict=verdict: verdict)
        with pytest.raises(sim.ScenarioError) as exc:
            sim.simulate_scenarios([option], trials=0)
        assert SECRET not in str(exc.value)
    # True TS shape still refills the local message.
    monkeypatch.setattr(
        sim, "_scenario_judge",
        lambda steps: {"outcome": "invalid", "step": 0,
                       "code": "trials_invalid", "field": "trials"})
    with pytest.raises(sim.ScenarioError, match="抽样次数"):
        sim.simulate_scenarios([option], trials=0)


def _defaults_call(monkeypatch, verdict):
    completion = {"completed": 1, "failed": 1, "total": 2}
    cycle = {"sample": 3, "p50_hours": 24.0, "p90_hours": 48.0}
    spend = {"total": {"cost_known_part": 10.0, "unpriced_rows": 0},
             "daily": [{"cost_known_part": 1.0}] * 4}

    class FakeClient:
        def call(self, *args, **kwargs):
            return verdict

    monkeypatch.setattr(defaults, "default_client", lambda: FakeClient())
    return defaults.judge_defaults(completion, cycle, spend, [1, 2])


_GOOD = {
    "error": None,
    "defaults": {"quantity": "1", "fixed_cost": "0",
                 "unit_cost": "10.000000", "lead_days": "1.0000",
                 "lead_std_days": "0.7809", "defect_rate": "0.5000",
                 "volatility": "0.0000"},
    "unit_cost_basis": True, "lead_basis": True, "defect_basis": True,
    "terminal": 2, "cycle_sample": 3, "daily_days": 4,
    "volatility_status": "derived",
    "note": "默认值取真实账本聚合，只供方案对比，不自动执行；"
            "None 字段须手填，假设逐条显式如上",
}


def test_defaults_verdict_refill_judged(monkeypatch):
    out = _defaults_call(monkeypatch, dict(_GOOD))
    assert out["defaults"]["unit_cost"] == 10.0
    bad = [
        "nope",
        {"error": {"api_key": SECRET}, "message": SECRET},
        {"error": "Weird", "message": SECRET},
        dict(_GOOD, unit_cost_basis="false"),
        dict(_GOOD, defaults=dict(_GOOD["defaults"],
                                  unit_cost={"api_key": SECRET})),
        dict(_GOOD, note={"api_key": SECRET}),
        dict(_GOOD, terminal={"api_key": SECRET}),
        dict(_GOOD, terminal=999),
        dict(_GOOD, api_key=SECRET),
        dict(_GOOD, volatility_status={"x": SECRET}),
        dict(_GOOD, cycle_sample=999),
    ]
    for verdict in bad:
        with pytest.raises(Exception) as exc:
            _defaults_call(monkeypatch, verdict)
        assert SECRET not in str(exc.value)


def test_defaults_fact_shapes_judged(monkeypatch):
    with pytest.raises(Exception) as exc:
        defaults._float_fact({"api_key": SECRET})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception):
        defaults._float_fact(True)
    assert defaults._float_fact(None) == {"t": "none"}
    assert defaults._float_fact(1.5) == {"t": "float", "v": 1.5}
