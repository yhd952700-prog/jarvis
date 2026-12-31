"""Dual-engine shard A negatives: lease decisions live in the TS core.

Real Node transport, no mocks.  Sidecar-unavailable uses a real transport
pointed at a missing TS file / missing node binary and must fail closed
with no Python fallback verdict.
"""
from pathlib import Path

import pytest

from src.computer.lease import ComputerLeaseRegistry, LeaseError
from src.dual_engine.computer import (
    ComputerRecoveryClient,
    node_oneshot_transport,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture()
def registry(tmp_path):
    clock = Clock()
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"), clock=clock)
    reg.clock = clock
    yield reg
    reg.close()


def _acquire(reg, **kw):
    kw.setdefault("company_id", "co1")
    kw.setdefault("space_id", "space-a")
    kw.setdefault("bot_id", "bot1")
    kw.setdefault("backend_kind", "sandbox")
    return reg.acquire(**kw)


def test_expired_lease_refused_and_stale_fence_refused(registry):
    lease = _acquire(registry, ttl_seconds=60)
    registry.clock.now += 61
    with pytest.raises(LeaseError) as e:
        registry.assert_action_allowed(
            lease.computer_id, space_id="space-a", bot_id="bot1",
            fence=lease.fence)
    assert e.value.reason == "lease_expired"
    again = _acquire(registry, computer_id=lease.computer_id)
    assert again.fence == lease.fence + 1
    with pytest.raises(LeaseError) as e2:
        registry.assert_action_allowed(
            lease.computer_id, space_id="space-a", bot_id="bot1",
            fence=lease.fence)  # old fence after re-acquire
    assert e2.value.reason == "stale_fence"
    with pytest.raises(LeaseError) as e3:
        registry.renew(lease.computer_id, space_id="space-a",
                       bot_id="bot1", fence=lease.fence)
    assert e3.value.reason == "stale_fence"


def test_renewal_before_expiry_does_not_expire(registry):
    lease = _acquire(registry, ttl_seconds=60)
    registry.clock.now += 59
    renewed = registry.renew(lease.computer_id, space_id="space-a",
                             bot_id="bot1", ttl_seconds=60,
                             fence=lease.fence)
    assert renewed.lease_expires_at > lease.lease_expires_at
    registry.clock.now += 30  # past the original expiry, still live
    ok = registry.assert_action_allowed(
        lease.computer_id, space_id="space-a", bot_id="bot1",
        fence=lease.fence)
    assert ok.computer_id == lease.computer_id


def test_foreign_holder_claim_refused(registry):
    lease = _acquire(registry)
    with pytest.raises(LeaseError) as e:
        _acquire(registry, bot_id="bot2", computer_id=lease.computer_id)
    assert e.value.reason == "computer_busy"


def test_sidecar_unavailable_fails_closed_no_fallback(tmp_path):
    for transport in (
        node_oneshot_transport(REPO_ROOT / "sidecar" / "src" / "missing.ts"),
        node_oneshot_transport(
            REPO_ROOT / "sidecar" / "src" / "computer-recovery.ts",
            node="jarvis-no-such-node-binary"),
    ):
        reg = ComputerLeaseRegistry(
            str(tmp_path / "down.db"),
            client=ComputerRecoveryClient(transport))
        with pytest.raises(LeaseError) as e:
            _acquire(reg)
        assert e.value.reason == "sidecar_unavailable"
        # Nothing was persisted by a fallback decision.
        assert reg.list_for_space("space-a") == []
        reg.close()


def test_registry_over_sidecar_ipc(tmp_path):
    """Production path: registry verdicts via supervisor IPC, not oneshot."""
    from src.dual_engine.supervisor import SidecarSupervisor

    clock = Clock()
    with SidecarSupervisor() as sup:
        reg = ComputerLeaseRegistry(
            str(tmp_path / "ipc.db"), clock=clock, sidecar=sup)
        lease = _acquire(reg, ttl_seconds=60)
        ok = reg.assert_action_allowed(
            lease.computer_id, space_id="space-a", bot_id="bot1",
            fence=lease.fence)
        assert ok.fence == lease.fence
        with pytest.raises(LeaseError) as e:
            _acquire(reg, bot_id="bot2", computer_id=lease.computer_id)
        assert e.value.reason == "computer_busy"
        reg.close()
