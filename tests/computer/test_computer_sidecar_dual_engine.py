"""Dual-engine Computer sidecar integration (Hughes 2026-12-19,
converged shard E: single top-level sidecar + dual_engine supervisor).

Real Node child process: transition verdicts land in the Python
SQLite truth, cross-Space and always-ask are refused by BOTH engines,
a killed sidecar fails closed (no Python duplicate transition logic),
and restart recovers.  Skipped only when no node binary exists.
"""
from __future__ import annotations

import shutil

import pytest

from src.computer.guard import ALWAYS_ASK_KINDS
from src.computer.lease import (
    ComputerLeaseRegistry, ComputerState, LeaseError, damage_recovery,
    is_abandoned_claim)
from src.dual_engine.computer import (
    ComputerSidecarClient, SidecarRefused, SidecarUnavailable)

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node binary required")


@pytest.fixture()
def client():
    c = ComputerSidecarClient()
    yield c
    c.close()


@pytest.fixture()
def registry(tmp_path, client):
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"),
                                sidecar_client=client)
    yield reg
    reg.close()


def _lease(registry, space="space-a", bot="bot1"):
    return registry.acquire(company_id="co1", space_id=space, bot_id=bot,
                            backend_kind="sandbox")


def test_health_and_cold_start(client):
    health = client.health()
    assert health["ok"] is True and health["engine"] == "node"
    assert client.cold_start_ms is not None and client.cold_start_ms > 0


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


def test_cross_space_refused_by_both_engines(registry, client):
    lease = _lease(registry)
    # Python engine refuses first.
    with pytest.raises(LeaseError) as exc:
        registry.transition(lease.computer_id, ComputerState.STOPPED,
                            space_id="space-b", bot_id="bot1")
    assert exc.value.reason == "cross_space"
    # Sidecar engine independently refuses the same request.
    with pytest.raises(SidecarRefused) as exc:
        client.call("computer.transition", {
            "companyId": "co1", "spaceId": "space-b", "botId": "bot1",
            "leaseSpaceId": "space-a", "leaseCompanyId": "co1",
            "leaseBotId": "bot1", "from": "running", "to": "stopped"})
    assert exc.value.reason == "cross_space"
    # Missing Space fails closed on the sidecar too.
    with pytest.raises(SidecarRefused) as exc:
        client.call("computer.transition", {
            "companyId": "co1", "botId": "bot1",
            "from": "running", "to": "stopped"})
    assert exc.value.reason == "space_missing"
    assert registry.get(lease.computer_id).state is ComputerState.RUNNING


def test_always_ask_refused_by_sidecar_and_mirror_pinned(client):
    for kind in ("purchase", "login_fill", "sudo", "host_access"):
        verdict = client.call("approval.validate", {
            "companyId": "co1", "spaceId": "s1", "botId": "b1",
            "backendKind": "sandbox", "kind": kind})
        assert verdict == {"allowed": False, "reason": "always_ask"}, kind
    # The sidecar mirror set must equal the Python guard set exactly:
    # probe every Python kind plus a benign control.
    for kind in ALWAYS_ASK_KINDS:
        verdict = client.call("approval.validate", {
            "companyId": "co1", "spaceId": "s1", "botId": "b1",
            "backendKind": "sandbox", "kind": kind})
        assert verdict["reason"] == "always_ask", kind
    verdict = client.call("approval.validate", {
        "companyId": "co1", "spaceId": "s1", "botId": "b1",
        "backendKind": "sandbox", "kind": "screenshot"})
    assert verdict["allowed"] is True


def test_local_desktop_default_off_refused_by_sidecar(client):
    verdict = client.call("approval.validate", {
        "companyId": "co1", "spaceId": "s1", "botId": "b1",
        "backendKind": "local", "spaceDesktopEnabled": False})
    assert verdict == {"allowed": False,
                       "reason": "space_desktop_disabled"}


def test_killed_sidecar_fails_closed_then_restart_recovers(registry,
                                                           client):
    lease = _lease(registry)
    registry.transition(lease.computer_id, ComputerState.SUSPENDED,
                        space_id="space-a", bot_id="bot1")
    client.kill_child_for_test()
    # Next call respawns transparently (crash recovery)...
    woken = registry.wake(lease.computer_id, space_id="space-a",
                          bot_id="bot1")
    assert woken.state is ComputerState.RUNNING
    # ...but an emergency-stopped sidecar refuses everything and the
    # Python truth does not move.
    client.emergency_stop()
    with pytest.raises(LeaseError) as exc:
        registry.transition(lease.computer_id, ComputerState.STOPPED,
                            space_id="space-a", bot_id="bot1")
    assert exc.value.reason == "sidecar_emergency_stopped"
    assert registry.get(lease.computer_id).state is ComputerState.RUNNING
    with pytest.raises(SidecarUnavailable):
        client.health()
    health = client.restart()
    assert health["ok"] is True
    moved = registry.transition(lease.computer_id, ComputerState.STOPPED,
                                space_id="space-a", bot_id="bot1")
    assert moved.state is ComputerState.STOPPED


def test_missing_node_fails_closed(tmp_path):
    dead = ComputerSidecarClient(node_binary="/nonexistent/node")
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"),
                                sidecar_client=dead)
    # Converged single authority: acquire itself is TS-decided, so a
    # missing Node fails closed at acquire (no Python fallback copy)
    # and nothing is persisted.
    with pytest.raises(LeaseError) as exc:
        reg.acquire(company_id="co1", space_id="s1", bot_id="b1",
                    backend_kind="sandbox")
    assert exc.value.reason == "sidecar_unavailable"
    assert reg.list_for_space("s1") == []
    reg.close()


def test_pure_decisions_delegate_to_sidecar(client):
    assert damage_recovery(healthy_save_after_recovery=False,
                           already_auto_recovered=True, fresh=True,
                           client=client) == "quarantine"
    assert damage_recovery(healthy_save_after_recovery=True,
                           already_auto_recovered=True, fresh=True,
                           client=client) == "destroy"
    assert is_abandoned_claim(None, 10**9, client=client) is False
    assert is_abandoned_claim(0.0, 301.0, client=client) is True


def test_approval_face_safety_floor(client):
    assert client.call("approval.answersAlone",
                       {"command": "ls -la"})["answersAlone"] is True
    assert client.call("approval.answersAlone",
                       {"command": "rm -rf /"})["answersAlone"] is False
    floor = client.call("approval.safetyFloor", {"command": "rm -rf /"})
    assert floor["clears"] is False and floor["block"]["rule"]
