"""Dual-engine resource steward core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import random
import shutil

import pytest


def _oneshot():
    from src.dual_engine.resource_steward import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.resource_steward as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


@pytest.fixture
def steward(monkeypatch, ts_core):
    from src.ai import resource_steward

    resource_steward._reset_for_tests()
    monkeypatch.setattr(resource_steward, "CACHE_TTL_SEC", 0.0)
    yield resource_steward
    resource_steward._reset_for_tests()


def _mock_sample(monkeypatch, steward, cpu, mem):
    monkeypatch.setattr(
        steward, "_sample_system", lambda: (float(cpu), float(mem), "mock"))


def test_pressure_levels_and_hysteresis(monkeypatch, steward):
    _mock_sample(monkeypatch, steward, 10, 20)
    info = steward.pressure()
    assert info["level"] == "normal"
    assert info["cpu_pct"] == 10.0
    assert info["owner_active"] is False

    _mock_sample(monkeypatch, steward, 95, 20)
    assert steward.pressure()["level"] == "normal"  # hysteresis pending
    assert steward.pressure()["level"] == "strained"  # confirmed
    _mock_sample(monkeypatch, steward, 5, 20)
    assert steward.pressure()["level"] == "strained"
    assert steward.pressure()["level"] == "normal"


def test_sampling_failure_stays_normal_without_numbers(monkeypatch, steward):
    def _boom():
        raise RuntimeError("psutil gone")

    monkeypatch.setattr(steward, "_sample_system", _boom)
    info = steward.pressure()
    assert info["level"] == "normal"
    assert info["cpu_pct"] is None
    assert info["mem_pct"] is None
    assert "sampling unavailable" in info["reason"]


def test_owner_activity_raises_level(monkeypatch, steward):
    _mock_sample(monkeypatch, steward, 50, 20)
    assert steward.pressure()["level"] == "normal"
    steward.note_owner_activity()
    steward.pressure()  # raw busy, hysteresis pending
    info = steward.pressure()
    assert info["owner_active"] is True
    assert info["level"] == "busy"


def test_throttle_mapping_and_light_short_circuit(monkeypatch, steward):
    calls = []
    monkeypatch.setattr(
        steward, "pressure",
        lambda: calls.append(1) or {
            "level": "strained", "cpu_pct": 99.0, "mem_pct": 99.0,
            "owner_active": False, "reason": "mock"})
    assert steward.throttle_decision("light") == "run"
    assert calls == []  # light never samples
    assert steward.throttle_decision("heavy") == "defer"
    assert steward.throttle_decision(1) == "run"
    assert steward.throttle_decision(3) == "defer"
    assert steward.throttle_decision(object()) == "defer"  # other -> normal


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.resource_steward as contract
    from src.ai import resource_steward as steward

    class _Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    steward._reset_for_tests()
    monkeypatch.setattr(steward, "CACHE_TTL_SEC", 0.0)
    monkeypatch.setattr(
        steward, "_sample_system", lambda: (10.0, 20.0, "mock"))
    info = steward.pressure()
    assert info["level"] == "strained"
    assert "core_unavailable" in info["reason"]
    assert info["cpu_pct"] == 10.0  # sampled numbers stay honest
    assert steward.throttle_decision("heavy") == "defer"
    assert steward.throttle_decision("light") == "defer"
    steward._reset_for_tests()


def test_space_claim_refused(ts_core):
    from src.dual_engine.resource_steward import (
        GLOBAL_SPACE,
        ResourceStewardRefusalError,
    )

    with pytest.raises(ResourceStewardRefusalError):
        ts_core.call("evaluate_pressure", GLOBAL_SPACE, {
            "cpu_pct": 10, "mem_pct": 20,
            "last_activity_age_sec": None, "activity_file_age_sec": None,
            "level": "normal", "pending_level": None, "pending_count": 0,
            "resource_steward_space_id": "other-space",
        })


# --- differential vs the deleted Python judgement (2000 cases) ---

_LEVELS = ("normal", "busy", "strained")
_ALIASES = {"light": "light", "low": "light", "normal": "normal",
            "medium": "normal", "heavy": "heavy", "high": "heavy"}


def _old_pressure(p):
    owner = any(
        age is not None and 0.0 <= age <= 120.0
        for age in (p["last_activity_age_sec"],
                    p["activity_file_age_sec"]))
    if p["cpu_pct"] is None:
        return {"sampling_unavailable": True, "owner_active": owner,
                "raw_level": None, "level": "normal",
                "pending_level": p["pending_level"],
                "pending_count": p["pending_count"]}
    cpu, mem = p["cpu_pct"], p["mem_pct"]
    if cpu >= 90.0 or mem >= 92.0:
        raw = "strained"
    elif cpu >= 70.0 or mem >= 80.0:
        raw = "busy"
    else:
        raw = "normal"
    if owner and raw != "strained" and (cpu >= 40.0 or mem >= 55.0):
        raw = _LEVELS[_LEVELS.index(raw) + 1]
    level, pending, count = p["level"], p["pending_level"], p["pending_count"]
    if raw == level:
        pending, count = None, 0
    elif raw == pending:
        count += 1
    else:
        pending, count = raw, 1
    if pending is not None and count >= 2:
        level, pending, count = raw, None, 0
    return {"sampling_unavailable": False, "owner_active": owner,
            "raw_level": raw, "level": level,
            "pending_level": pending, "pending_count": count}


def _old_throttle(p):
    if p["weight_kind"] == "number":
        value = p["weight_number"]
        weight = "light" if value <= 1 else "heavy" if value >= 3 else "normal"
    elif p["weight_kind"] == "string":
        weight = _ALIASES.get(p["weight_text"].strip().lower(), "normal")
    else:
        weight = "normal"
    if weight == "light":
        return {"weight": weight, "decision": "run"}
    if p["level"] is None:
        return {"weight": weight, "decision": None}
    level, owner = p["level"], p["owner_active"]
    if level == "strained":
        decision = "defer"
    elif level == "busy":
        decision = "defer" if weight == "heavy" and owner else "slow"
    else:
        decision = "slow" if weight == "heavy" and owner else "run"
    return {"weight": weight, "decision": decision}


def test_differential_2000_cases():
    """2000-case differential vs the deleted Python judgement, one
    node process importing the TS core dispatch directly."""
    import json
    import subprocess
    from pathlib import Path

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    rng = random.Random(20261220)
    ages = [None, -10.0, 0.0, 30.0, 119.9, 120.0, 120.1, 999.0]
    weights = [
        {"weight_kind": "string", "weight_text": text}
        for text in ("light", " LOW ", "normal", "medium", "heavy",
                     "High", "urgent", "")
    ] + [
        {"weight_kind": "number", "weight_number": value}
        for value in (-1, 0, 1, 1.5, 2, 2.9, 3, 10)
    ] + [{"weight_kind": "other"}]
    cases = []
    for i in range(2000):
        if i % 2 == 0:
            pending = rng.choice([None, "normal", "busy", "strained"])
            sampled = rng.random() < 0.85
            cases.append({"method": "evaluate_pressure", "params": {
                "cpu_pct": rng.uniform(0, 110) if sampled else None,
                "mem_pct": rng.uniform(0, 110) if sampled else None,
                "last_activity_age_sec": rng.choice(ages),
                "activity_file_age_sec": rng.choice(ages),
                "level": rng.choice(_LEVELS),
                "pending_level": pending,
                "pending_count": rng.choice([1, 2]) if pending else 0,
            }})
        else:
            level = rng.choice([None, "normal", "busy", "strained"])
            params = dict(rng.choice(weights))
            params["level"] = level
            if level is not None:
                params["owner_active"] = rng.random() < 0.5
            cases.append({"method": "throttle_decision", "params": params})
    core = (Path(__file__).resolve().parent.parent
            / "sidecar" / "src" / "resource-steward.ts")
    script = (
        "import { dispatchResourceSteward } from "
        + json.dumps(core.as_uri()) + ";\n"
        "let data = ''; process.stdin.on('data', (c) => data += c);\n"
        "process.stdin.on('end', () => {\n"
        "  const cases = JSON.parse(data);\n"
        "  const out = cases.map((c) => dispatchResourceSteward({"
        "space_id: 'global_legacy', method: c.method, params: c.params}));\n"
        "  process.stdout.write(JSON.stringify(out));\n"
        "});\n"
    )
    proc = subprocess.run(
        [os.environ.get("JARVIS_NODE_BIN") or "node",
         "--input-type=module", "-e", script],
        input=json.dumps(cases), capture_output=True, text=True,
        timeout=120)
    assert proc.returncode == 0, proc.stderr
    got = json.loads(proc.stdout)
    want = [
        _old_pressure(c["params"])
        if c["method"] == "evaluate_pressure"
        else _old_throttle(c["params"])
        for c in cases
    ]
    assert got == want
