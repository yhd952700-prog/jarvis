"""Final Space layer negatives: signed envelope == params space, cross-Space
computer refused by TS core, gate enforce_space default fail-closed."""
from __future__ import annotations
import shutil
from pathlib import Path
import pytest
from src.dual_engine.supervisor import SidecarSupervisor
from src.dual_engine.protocol import SidecarError
from src.dual_engine.gate import GateContext, SidecarCall, evaluate_sidecar_call

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node required")

PAYLOAD = {
    "computer": {"homeRevisionAtMs": 11, "autoRecoveredAtMs": 10, "space_id": "space-a"},
    "ref": {"providerRef": "m", "kind": "fake", "fresh": True, "space_id": "space-a"},
}

def test_computer_recovery_space_final_layer():
    with SidecarSupervisor() as sup:
        ok = sup.call("computer.recovery",
                      {"space_id": "space-a", "op": "damage_recovery", "payload": PAYLOAD},
                      space_id="space-a")
        assert ok["outcome"]["decision"] == "destroy"
        # envelope/params space mismatch refused
        with pytest.raises(SidecarError):
            sup.call("computer.recovery",
                     {"space_id": "space-a", "op": "damage_recovery", "payload": PAYLOAD},
                     space_id="space-b")
        # missing envelope space refused
        with pytest.raises(SidecarError):
            sup.call("computer.recovery",
                     {"space_id": "space-a", "op": "damage_recovery", "payload": PAYLOAD})
        # cross-Space computer object refused by TS core
        bad = {"computer": {**PAYLOAD["computer"], "space_id": "space-b"}, "ref": PAYLOAD["ref"]}
        with pytest.raises(SidecarError):
            sup.call("computer.recovery",
                     {"space_id": "space-a", "op": "damage_recovery", "payload": bad},
                     space_id="space-a")

def test_gate_space_default_enforced():
    ctx = GateContext(company_id="c1", space_id="", bot_id="b1", actor="owner")
    call = SidecarCall(operation="computer.recovery", payload={})
    assert not evaluate_sidecar_call(ctx, call).allowed
