"""Dual-engine Computer sidecar integration (Hughes 2026-12-19;
backend-five4 + dual-engine shard E convergences merged semantically:
computer.lease/approval.validate/system.* and
computer.lifecycle/approval.face on the one sidecar).

Real Node child process under the one supervisor (HMAC loopback IPC):
transition verdicts land in the Python SQLite truth, cross-Space and
always-ask are refused by BOTH engines, a stopped sidecar fails
closed (no Python duplicate transition logic, no silent respawn after
emergency stop), and explicit reset recovers.  Skipped only when no
node binary exists.
"""
from __future__ import annotations

import shutil

import pytest

from src.computer.guard import ALWAYS_ASK_KINDS
from src.computer.lease import (
    ComputerLeaseRegistry, ComputerState, LeaseError, damage_recovery,
    is_abandoned_claim)
from src.dual_engine.computer import (
    ComputerContractError, ComputerRecoveryClient, ComputerSidecarClient,
    SidecarRefused, ComputerSidecarUnavailable, default_client,
    reset_default_client, sidecar_transport)
from src.dual_engine.protocol import SidecarError
from src.dual_engine.supervisor import SidecarConfig, SidecarSupervisor

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node binary required")


@pytest.fixture()
def supervisor():
    sup = SidecarSupervisor()
    sup.start()
    yield sup
    sup.stop()


@pytest.fixture()
def client(supervisor):
    # Converged facade over the SAME supervisor/process (no second sidecar).
    return ComputerSidecarClient(supervisor=supervisor)


@pytest.fixture()
def registry(tmp_path, supervisor):
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"),
                                sidecar=supervisor)
    yield reg
    reg.close()


def _lease(registry, space="space-a", bot="bot1"):
    return registry.acquire(company_id="co1", space_id=space, bot_id=bot,
                            backend_kind="sandbox")


def _approval(supervisor, space, params):
    return supervisor.call(
        "approval.validate",
        {"space_id": space, "op": "validate", "payload": params},
        space_id=space)["outcome"]


def test_health_and_handshake(supervisor):
    assert supervisor.health()["status"] == "ok"
    shake = supervisor.handshake()
    assert shake["stateless"] is True
    for op in ("computer.lease", "approval.validate", "system.idle_sweep"):
        assert op in shake["methods"], op


def test_transition_verdict_lands_in_python_truth(registry):
    lease = _lease(registry)
    moved = registry.transition(lease.computer_id,
                                ComputerState.SUSPENDED,
                                space_id="space-a", bot_id="bot1")
    assert moved.state is ComputerState.SUSPENDED
    assert registry.get(lease.computer_id).state is ComputerState.SUSPENDED
    with pytest.raises(LeaseError) as exc:
        registry.transition(lease.computer_id, ComputerState.RUNNING,
                            space_id="space-a", bot_id="bot1")
    assert exc.value.reason == "illegal_transition"
    assert registry.get(lease.computer_id).state is ComputerState.SUSPENDED


def test_cross_space_refused_by_both_engines(registry, supervisor):
    lease = _lease(registry)
    with pytest.raises(LeaseError) as exc:
        registry.transition(lease.computer_id, ComputerState.STOPPED,
                            space_id="space-b", bot_id="bot1")
    assert exc.value.reason == "cross_space"
    # Sidecar approval face independently refuses the same context.
    verdict = _approval(supervisor, "space-b", {
        "companyId": "co1", "botId": "bot1", "leaseSpaceId": "space-a",
        "leaseCompanyId": "co1", "leaseBotId": "bot1",
        "backendKind": "sandbox"})
    assert verdict == {"allowed": False, "reason": "cross_space"}
    # Envelope/params Space mismatch is refused by the IPC contract.
    with pytest.raises(SidecarError):
        supervisor.call(
            "computer.lease",
            {"space_id": "space-a", "op": "lease_transition",
             "payload": {}},
            space_id="space-b")
    # system.idle_sweep must not claim a Space.
    with pytest.raises(SidecarError):
        supervisor.call("system.idle_sweep", {"payload": {}},
                        space_id="space-a")
    assert registry.get(lease.computer_id).state is ComputerState.RUNNING


def test_always_ask_refused_by_sidecar_and_mirror_pinned(supervisor):
    for kind in ALWAYS_ASK_KINDS:
        verdict = _approval(supervisor, "s1", {
            "companyId": "co1", "botId": "b1", "backendKind": "sandbox",
            "kind": kind})
        assert verdict == {"allowed": False, "reason": "always_ask"}, kind
    verdict = _approval(supervisor, "s1", {
        "companyId": "co1", "botId": "b1", "backendKind": "sandbox",
        "kind": "screenshot"})
    assert verdict["allowed"] is True


def test_local_desktop_default_off_refused_by_sidecar(supervisor):
    verdict = _approval(supervisor, "s1", {
        "companyId": "co1", "botId": "b1", "backendKind": "local",
        "spaceDesktopEnabled": False})
    assert verdict == {"allowed": False,
                       "reason": "space_desktop_disabled"}


def test_default_registry_auto_supervisor_and_emergency_stop(tmp_path):
    reset_default_client()
    try:
        reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
        assert reg._client.supervisor is not None
        lease = _lease(reg)  # lazy-starts the one supervisor
        assert default_client().supervisor.state.value == "running"
        # Emergency stop: default client fails closed, truth unmoved,
        # and does not silently respawn.
        default_client().supervisor.stop()
        with pytest.raises(LeaseError) as exc:
            reg.transition(lease.computer_id, ComputerState.STOPPED,
                           space_id="space-a", bot_id="bot1")
        assert exc.value.reason == "sidecar_unavailable"
        assert reg.get(lease.computer_id).state is ComputerState.RUNNING
        reg.close()
    finally:
        reset_default_client()
    # Explicit reset is the recovery path.
    reg = ComputerLeaseRegistry(str(tmp_path / "leases2.db"))
    try:
        lease = _lease(reg)
        assert lease.state is ComputerState.RUNNING
    finally:
        reg.close()
        reset_default_client()


def test_missing_node_fails_closed(tmp_path):
    dead = SidecarSupervisor(SidecarConfig(node_executable="/nonexistent/node"))
    client = ComputerRecoveryClient(sidecar_transport(dead))
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"), client=client)
    with pytest.raises(LeaseError) as exc:
        _lease(reg, space="s1", bot="b1")
    assert exc.value.reason == "sidecar_unavailable"
    reg.close()


def test_pure_decisions_delegate_to_sidecar(supervisor):
    client = ComputerRecoveryClient(sidecar_transport(supervisor))
    assert damage_recovery(healthy_save_after_recovery=False,
                           already_auto_recovered=True, fresh=True,
                           client=client) == "quarantine"
    assert damage_recovery(healthy_save_after_recovery=True,
                           already_auto_recovered=True, fresh=True,
                           client=client) == "destroy"
    assert is_abandoned_claim(None, 10**9, client=client) is False
    assert is_abandoned_claim(0.0, 301.0, client=client) is True


def test_approval_face_safety_floor(supervisor):
    floor = supervisor.call(
        "approval.validate",
        {"space_id": "s1", "op": "safety_floor",
         "payload": {"command": "rm -rf /"}},
        space_id="s1")["outcome"]
    assert floor["clears"] is False and floor["block"]["rule"]
    floor = supervisor.call(
        "approval.validate",
        {"space_id": "s1", "op": "safety_floor",
         "payload": {"command": "ls -la"}},
        space_id="s1")["outcome"]
    assert floor["clears"] is True


def test_idle_sweep_system_op(registry):
    lease = _lease(registry)
    outcome_client = registry._client
    verdict = outcome_client.lease_decide("lease_idle_sweep", "", {
        "now_ms": int((lease.last_activity_at + 601) * 1000),
        "idle_ms": None,
        "leases": [lease._snapshot()]})
    assert verdict["sweep_ids"] == [lease.computer_id]
    with pytest.raises(ComputerContractError):
        outcome_client.lease_decide("lease_nope", "s1", {})


# --- converged shard E surface (facade over the same supervisor) ---

def test_facade_health_and_cold_start(client):
    health = client.health()
    assert health["ok"] is True and health["engine"] == "node"
    assert client.cold_start_ms is not None and client.cold_start_ms > 0


def test_facade_cross_space_and_missing_space_refused(client):
    with pytest.raises(SidecarRefused) as exc:
        client.call("computer.transition", {
            "companyId": "co1", "spaceId": "space-b", "botId": "bot1",
            "leaseSpaceId": "space-a", "leaseCompanyId": "co1",
            "leaseBotId": "bot1", "from": "running", "to": "stopped"})
    assert exc.value.reason == "cross_space"
    with pytest.raises(SidecarRefused) as exc:
        client.call("computer.transition", {
            "companyId": "co1", "botId": "bot1",
            "from": "running", "to": "stopped"})
    assert exc.value.reason == "space_missing"


def test_facade_always_ask_and_safety_floor(client):
    for kind in ALWAYS_ASK_KINDS:
        verdict = client.call("approval.validate", {
            "companyId": "co1", "spaceId": "s1", "botId": "b1",
            "backendKind": "sandbox", "kind": kind})
        assert verdict["reason"] == "always_ask", kind
    assert client.call("approval.answersAlone",
                       {"command": "ls -la"})["answersAlone"] is True
    assert client.call("approval.answersAlone",
                       {"command": "rm -rf /"})["answersAlone"] is False
    floor = client.call("approval.safetyFloor", {"command": "rm -rf /"})
    assert floor["clears"] is False


def test_killed_sidecar_fails_closed_then_restart_recovers(tmp_path):
    facade = ComputerSidecarClient()
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"),
                                sidecar_client=facade)
    try:
        lease = _lease(reg)
        reg.transition(lease.computer_id, ComputerState.SUSPENDED,
                       space_id="space-a", bot_id="bot1")
        facade.kill_child_for_test()
        # Next call respawns transparently (crash recovery)...
        woken = reg.wake(lease.computer_id, space_id="space-a",
                         bot_id="bot1")
        assert woken.state is ComputerState.RUNNING
        # ...but an emergency-stopped sidecar refuses everything and
        # the Python truth does not move.
        facade.emergency_stop()
        with pytest.raises(LeaseError) as exc:
            reg.transition(lease.computer_id, ComputerState.STOPPED,
                           space_id="space-a", bot_id="bot1")
        assert exc.value.reason == "sidecar_emergency_stopped"
        assert reg.get(lease.computer_id).state is ComputerState.RUNNING
        with pytest.raises(ComputerSidecarUnavailable):
            facade.health()
        health = facade.restart()
        assert health["ok"] is True
        moved = reg.transition(lease.computer_id, ComputerState.STOPPED,
                               space_id="space-a", bot_id="bot1")
        assert moved.state is ComputerState.STOPPED
    finally:
        reg.close()
        facade.close()


def test_facade_missing_node_fails_closed(tmp_path):
    dead = ComputerSidecarClient(node_binary="/nonexistent/node")
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"),
                                sidecar_client=dead)
    try:
        with pytest.raises(LeaseError):
            reg.acquire(company_id="co1", space_id="s1", bot_id="b1",
                        backend_kind="sandbox")
        assert reg.list_for_space("s1") == []
    finally:
        reg.close()


def test_face_lifecycle_payload_space_claim_must_match_envelope(supervisor):
    # approval.face validate: payload spaceId is the operative
    # context; claiming space-b under a space-a envelope/params (or
    # with no envelope Space at all) is refused by the IPC guard,
    # same semantics as the strict approval.validate route.
    ctx = {"companyId": "co1", "spaceId": "space-b", "botId": "b1",
           "backendKind": "sandbox"}
    with pytest.raises(SidecarError):
        supervisor.call(
            "approval.face",
            {"space_id": "space-a", "op": "validate", "payload": ctx},
            space_id="space-a")
    with pytest.raises(SidecarError):
        supervisor.call(
            "approval.face",
            {"space_id": "space-b", "op": "validate", "payload": ctx})
    # Matching claim + envelope still serves the verdict.
    verdict = supervisor.call(
        "approval.face",
        {"space_id": "space-b", "op": "validate", "payload": ctx},
        space_id="space-b")["outcome"]
    assert verdict == {"allowed": True}
    # Spaceless pure ops stay spaceless (no claimed Space).
    info = supervisor.call(
        "approval.face",
        {"space_id": "", "op": "info", "payload": {}})["outcome"]
    assert info["safetyFloorOn"] is True
    # Reserved envelope Space on spaceless methods: accepted, never
    # trusted (pinned contract); system.* refuse it (checked in
    # test_cross_space_refused_by_both_engines).
    echo = supervisor.call("probe.echo", {"message": "x"},
                           space_id="space-a")
    assert echo["message"] == "x"
