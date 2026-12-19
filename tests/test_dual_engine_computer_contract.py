"""Cross-engine contract tests: Python -> real Node 24 -> TS core.

No mocks. The transport spawns Node on sidecar/src/computer-recovery.ts
(erasable-syntax TypeScript, no build step) and speaks the JSON envelope
defined in src/dual_engine/computer.py. Skips only when Node is absent;
on a dual-engine machine Node is required, so a skip here is a defect to
report, not a pass.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from src.dual_engine.computer import (
    ComputerContractError,
    ComputerRecoveryClient,
    CrossSpaceError,
    IllegalTransitionError,
    MissingSpaceError,
    build_request,
    node_oneshot_transport,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TS_CORE = REPO_ROOT / "sidecar" / "src" / "computer-recovery.ts"
SPACE = "space-a"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not TS_CORE.exists(),
    reason="dual-engine Node runtime / TS core not present",
)


@pytest.fixture(scope="module")
def client() -> ComputerRecoveryClient:
    return ComputerRecoveryClient(node_oneshot_transport(TS_CORE))


def test_damage_recovery_decision_crosses_engines(client: ComputerRecoveryClient) -> None:
    decision = client.damage_recovery(
        SPACE,
        {"homeRevisionAtMs": 11, "autoRecoveredAtMs": 10, "space_id": SPACE},
        {"providerRef": "machine", "kind": "fake", "fresh": True, "space_id": SPACE},
    )
    assert decision == "destroy"
    # No strictly newer save -> quarantine, even for a fresh machine.
    decision = client.damage_recovery(
        SPACE,
        {"homeRevisionAtMs": 10, "autoRecoveredAtMs": 10, "space_id": SPACE},
        {"providerRef": "machine", "kind": "fake", "fresh": True, "space_id": SPACE},
    )
    assert decision == "quarantine"


def test_failed_provision_quarantine_and_control_release(
    client: ComputerRecoveryClient,
) -> None:
    result = client.failed_provision(
        SPACE,
        {
            "state": "running",
            "providerRef": "machine",
            "kind": "fake",
            "restorePending": False,
            "space_id": SPACE,
        },
        {
            "provisioned": {"providerRef": "machine", "kind": "fake", "space_id": SPACE},
            "reconnecting": True,
            "pendingRevoke": False,
            "incomplete": False,
            "damaged": True,
            "unsafeStop": False,
            "rollbackFailed": False,
            "reclaimed": False,
        },
    )
    assert result["data"]["state"] == "quarantined"
    assert result["releaseControl"] is True
    assert result["data"]["controlHolder"] == "none"
    assert result["data"]["restorePending"] is True


def test_lease_expiry_never_resurrects_and_release_keeps_fence(
    client: ComputerRecoveryClient,
) -> None:
    lease = {
        "space_id": SPACE,
        "computerId": "pc-1",
        "botId": "bot-1",
        "runId": "run-1",
        "fence": 3,
        "expiresAtMs": 2000,
    }
    assert client.lease_renew(SPACE, lease, now_ms=1000) == 1000 + 5 * 60_000
    assert client.lease_renew(SPACE, lease, now_ms=2000) is None
    released = client.lease_release(SPACE, lease, now_ms=1500)
    assert released["expiresAtMs"] == 1500
    assert released["fence"] == 3
    check = client.lease_check(
        SPACE, [lease], computer_id="pc-1", bot_id="bot-2", now_ms=1000
    )
    assert check == {"hasForeignLease": True, "heldByNobodyElse": False}


def test_negative_cross_space_refused(client: ComputerRecoveryClient) -> None:
    with pytest.raises(CrossSpaceError):
        client.assert_transition(
            SPACE, "running", "stopped", computer_space_id="space-b"
        )
    with pytest.raises(CrossSpaceError):
        client.lease_renew(
            SPACE,
            {
                "space_id": "space-b",
                "computerId": "pc-1",
                "botId": "bot-1",
                "runId": "run-1",
                "fence": 1,
                "expiresAtMs": 2000,
            },
            now_ms=1000,
        )


def test_negative_illegal_transition_refused(client: ComputerRecoveryClient) -> None:
    assert client.assert_transition(SPACE, "booting", "running")["to"] == "running"
    with pytest.raises(IllegalTransitionError):
        client.assert_transition(SPACE, "stopped", "running")
    with pytest.raises(IllegalTransitionError):
        client.assert_transition(SPACE, "suspended", "running")


def test_negative_missing_space_and_unknown_method_fail_closed(
    client: ComputerRecoveryClient,
) -> None:
    with pytest.raises(MissingSpaceError):
        client.assert_transition("", "booting", "running")
    with pytest.raises(MissingSpaceError):
        build_request("assert_transition", "  ", {})
    with pytest.raises(ComputerContractError):
        build_request("melt_computer", SPACE, {})
