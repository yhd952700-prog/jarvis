"""Convergence contract: exactly one sidecar supervisor / IPC / contract.

Backend five-fusion batch 4 shard A. Two sidecars existed:
integration ``src/computer/sidecar`` (stdio JSON-RPC +
``sidecar_client.py`` supervisor) and dual-engine root ``sidecar/``
(HMAC loopback IPC + ``src/dual_engine`` supervisor/client/protocol).
The dual-engine stack is the single authority; the integration
Rakazo/OpenMausBot cores live inside it as ops. These tests fail if a
second supervisor, IPC server, or contract reappears.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_single_ipc_server_and_no_stdio_sidecar():
    assert (ROOT / "sidecar/src/server.ts").is_file()
    assert not (ROOT / "src/computer/sidecar").exists()
    assert not (ROOT / "src/computer/sidecar_client.py").exists()


def test_single_supervisor_client_contract():
    assert (ROOT / "src/dual_engine/supervisor.py").is_file()
    assert (ROOT / "src/dual_engine/client.py").is_file()
    assert (ROOT / "src/dual_engine/protocol.py").is_file()
    assert (ROOT / "sidecar/src/protocol.ts").is_file()
    # No second supervisor/client hiding under src/computer.
    computer = ROOT / "src/computer"
    names = {p.name for p in computer.glob("*.py")}
    assert "sidecar_client.py" not in names
    assert "supervisor.py" not in names


def test_contract_has_computer_and_idle_sweep_system_ops():
    from src.dual_engine.protocol import METHOD_SCHEMAS

    for op in (
        "computer.lease",
        "computer.recovery",
        "computer.idle",
        "approval.validate",
        "security.sandbox_validate",
        "security.tool_policy",
        "system.idle_sweep",
        "system.lease_pure",
        "computer.lifecycle",
        "approval.face",
    ):
        assert op in METHOD_SCHEMAS, op
    ts = (ROOT / "sidecar/src/protocol.ts").read_text()
    for op in ("computer.lease", "approval.validate", "system.idle_sweep"):
        assert f'"{op}"' in ts, op


def test_default_registry_auto_wires_supervisor():
    from src.computer.lease import ComputerLeaseRegistry

    registry = ComputerLeaseRegistry(":memory:")
    try:
        # Default construction must attach the dual-engine client
        # (supervisor-backed) without caller wiring; decisions fail
        # closed through it rather than a Python rule copy.
        assert registry._client is not None
        assert registry._client.supervisor is not None
    finally:
        registry.close()


def test_lease_py_carries_no_decision_rules():
    text = (ROOT / "src/computer/lease.py").read_text()
    # No Python decision table copy. The converged facade alias
    # (sidecar_client= kwarg) routes to the one supervisor and is not
    # a second supervisor/IPC; the banned file is checked above.
    assert "TRANSITIONS" not in text
    # damage_recovery/is_abandoned_claim are delegating wrappers only.
    assert 'lease_damage_recovery' in text and '_decide(' in text
