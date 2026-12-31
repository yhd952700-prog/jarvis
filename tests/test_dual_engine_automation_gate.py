"""Dual-engine automation gate core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import random
import shutil

import pytest


def _oneshot():
    from src.dual_engine.automation_gate import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.automation_gate as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _gate(**over):
    from src.automation.gate import AutomationGate

    env = {
        "JARVIS_AUTOMATION_ENABLED": "1",
        "JARVIS_AUTOMATION_BACKEND": "native",
    }
    env.update(over.pop("env", {}))
    kwargs = {
        "env": env,
        "principal_kind_resolver": lambda p: "human",
        "space_member_checker": lambda p, s: True,
        "space_desktop_checker": lambda s: True,
    }
    kwargs.update(over)
    return AutomationGate(**kwargs)


def test_four_gates_open_and_closed(ts_core):
    decision = _gate().evaluate("owner", space_id="space-1")
    assert decision.allowed is True
    assert decision.reason == "open"
    assert decision.backend_kind.value == "native"
    assert decision.space_id == "space-1"

    closed = _gate(env={"JARVIS_AUTOMATION_ENABLED": "off"}).evaluate(
        "owner", space_id="space-1")
    assert closed.allowed is False
    assert closed.reason == "assembly_closed"

    missing = _gate().evaluate("owner")
    assert missing.allowed is False
    assert missing.reason == "space_missing"


def test_member_desktop_short_circuit_order(ts_core):
    calls = []

    def member(p, s):
        calls.append("member")
        return False

    def desktop(s):
        calls.append("desktop")
        return True

    gate = _gate(space_member_checker=member, space_desktop_checker=desktop)
    decision = gate.evaluate("owner", space_id="space-1")
    assert decision.reason == "space_closed"
    assert calls == ["member"]  # desktop never queried after member fail

    calls.clear()
    _gate(space_member_checker=member,
          space_desktop_checker=desktop).evaluate("owner")
    assert calls == []  # no Space: neither check runs


def test_observation_gate(ts_core):
    from src.automation.observe import ObservationGate, ObservationPolicy

    policy = ObservationPolicy(enabled=True)
    gate = ObservationGate(
        policy, principal_kind_resolver=lambda p: "human")
    decision = gate.evaluate("owner")
    assert decision.allowed is True
    assert decision.reason == "open"

    bot = ObservationGate(
        policy, principal_kind_resolver=lambda p: "bot").evaluate("bot-1")
    assert bot.allowed is False
    assert bot.reason == "principal_closed"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.automation_gate as contract
    from src.automation.observe import ObservationGate, ObservationPolicy

    class _Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    decision = _gate().evaluate("owner", space_id="space-1")
    assert decision.allowed is False
    assert decision.reason == "core_unavailable"
    assert decision.assembly_open is False
    assert decision.space_open is False
    assert decision.backend_kind is None

    policy = ObservationPolicy(enabled=True)
    obs = ObservationGate(
        policy, principal_kind_resolver=lambda p: "human").evaluate("owner")
    assert obs.allowed is False
    assert obs.reason == "core_unavailable"
    assert obs.enabled is True  # config fact stays honest


def test_space_claim_refused(ts_core):
    from src.dual_engine.automation_gate import (
        GLOBAL_SPACE,
        AutomationGateRefusalError,
    )

    with pytest.raises(AutomationGateRefusalError):
        ts_core.call("evaluate_gate", GLOBAL_SPACE, {
            "assembly_value": "1", "backend_value": "native",
            "backend_kinds": ["native"], "principal_present": True,
            "principal_kind": "human", "space_present": False,
            "member_ok": None, "desktop_open": None,
            "automation_gate_space_id": "other-space",
        })


# --- differential vs the deleted Python judgement (2000 cases) ---

_TRUTHY = {"1", "true", "yes", "on"}
_BACKEND_KINDS = {"fake", "native", "browser", "android"}


def _old_gate(p):
    assembly_open = str(p["assembly_value"] or "").strip().lower() in _TRUTHY
    raw = str(p["backend_value"] or "").strip().lower()
    kinds = tuple(str(k).strip().lower() for k in p["backend_kinds"])
    backend_open = raw in kinds
    backend_kind = None
    if backend_open:
        if raw in _BACKEND_KINDS:
            backend_kind = raw
        else:
            backend_open = False
    kind = str(p["principal_kind"] or "").strip().lower() or "unknown"
    principal_open = bool(p["principal_present"]) and kind == "human"
    space_open = bool(p["space_present"]) and bool(p["member_ok"]) \
        and bool(p["desktop_open"])
    reasons = []
    if not assembly_open:
        reasons.append("assembly_closed")
    if not backend_open:
        reasons.append("backend_closed")
    if not principal_open:
        reasons.append("principal_closed")
    if not space_open:
        reasons.append("space_closed" if p["space_present"]
                       else "space_missing")
    return {
        "allowed": assembly_open and backend_open and principal_open
        and space_open,
        "reason": ";".join(reasons) or "open",
        "assembly_open": assembly_open,
        "backend_open": backend_open,
        "principal_open": principal_open,
        "space_open": space_open,
        "backend_kind": backend_kind,
        "principal_kind": kind,
    }


def _old_observation(p):
    kind = str(p["principal_kind"] or "").strip().lower() or "unknown"
    principal_open = bool(p["principal_present"]) and kind == "human"
    reasons = []
    if not p["enabled"]:
        reasons.append("observation_disabled_by_config")
    if not principal_open:
        reasons.append("principal_closed")
    return {
        "allowed": bool(p["enabled"]) and principal_open,
        "reason": ";".join(reasons) or "open",
        "enabled": bool(p["enabled"]),
        "principal_open": principal_open,
        "principal_kind": kind,
    }


def test_differential_2000_cases():
    """2000-case differential vs the deleted Python judgement, one
    node process importing the TS core dispatch directly."""
    import json
    import subprocess
    from pathlib import Path

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    rng = random.Random(20261220)
    assembly = ["1", "true", " YES ", "on", "0", "off", "enabled", "", None]
    backends = ["native", " Native ", "fake", "browser", "android",
                "quantum", "", None]
    kind_sets = [["native"], ["native", "fake"], [" NATIVE "],
                 ["quantum"], [], ["browser", "android"]]
    kinds = ["human", " Human ", "bot", "unknown", ""]
    cases = []
    for i in range(2000):
        if i % 2 == 0:
            space_present = rng.random() < 0.7
            member_ok = rng.random() < 0.7 if space_present else None
            desktop_open = rng.random() < 0.7 if member_ok else None
            cases.append({"method": "evaluate_gate", "params": {
                "assembly_value": rng.choice(assembly),
                "backend_value": rng.choice(backends),
                "backend_kinds": rng.choice(kind_sets),
                "principal_present": rng.random() < 0.8,
                "principal_kind": rng.choice(kinds),
                "space_present": space_present,
                "member_ok": member_ok,
                "desktop_open": desktop_open,
            }})
        else:
            cases.append({"method": "evaluate_observation", "params": {
                "enabled": rng.random() < 0.5,
                "principal_present": rng.random() < 0.8,
                "principal_kind": rng.choice(kinds),
            }})
    core = (Path(__file__).resolve().parent.parent
            / "sidecar" / "src" / "automation-gate.ts")
    script = (
        "import { dispatchAutomationGate } from "
        + json.dumps(core.as_uri()) + ";\n"
        "let data = ''; process.stdin.on('data', (c) => data += c);\n"
        "process.stdin.on('end', () => {\n"
        "  const cases = JSON.parse(data);\n"
        "  const out = cases.map((c) => dispatchAutomationGate({"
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
        _old_gate(c["params"]) if c["method"] == "evaluate_gate"
        else _old_observation(c["params"])
        for c in cases
    ]
    assert got == want
