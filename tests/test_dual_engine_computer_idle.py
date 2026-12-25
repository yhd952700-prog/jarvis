"""Cross-engine contract tests: Python -> real Node 24 -> TS idle core.

No mocks. Transport spawns Node on sidecar/src/computer-idle.ts
(erasable-syntax TypeScript, no build step). Negatives: illegal wake
states refused, missing/cross Space refused, sidecar unavailable
fails closed with no Python fallback decision.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from src.computer.lease import ComputerLeaseRegistry, ComputerState
from src.dual_engine.computer import (
    ComputerIdleClient,
    CrossSpaceError,
    IllegalTransitionError,
    MissingSpaceError,
    SidecarUnavailableError,
    node_oneshot_transport,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TS_CORE = REPO_ROOT / "sidecar" / "src" / "computer-idle.ts"
SPACE = "space-a"
NOW_MS = 1_700_000_000_000

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not TS_CORE.exists(),
    reason="dual-engine Node runtime / TS idle core not present",
)

BASE = {
    "state": "running",
    "providerRef": "machine",
    "kind": "sandbox",
    "space_id": SPACE,
    "updatedAtMs": NOW_MS,
    "runningSinceMs": NOW_MS,
    "runsOnUserMachine": False,
    "billsWhileRunning": True,
    "activeControl": False,
    "allowanceUsed": False,
    "holdingRunStatus": None,
    "takeoverGraceEndsAtMs": None,
    "backgroundWork": "idle",
    "codingAgentActive": False,
    "lastActivityAtMs": NOW_MS - 900_000,
}


@pytest.fixture(scope="module")
def client() -> ComputerIdleClient:
    return ComputerIdleClient(node_oneshot_transport(TS_CORE))


def test_idle_config_defaults_cross_engines(client: ComputerIdleClient) -> None:
    config = client.idle_config(SPACE, env={}, now_ms=NOW_MS)
    assert config["enabled"] is True
    assert config["sandboxIdleMs"] == 600_000
    assert config["computerMaxActiveMs"] == 7_200_000


def test_sleep_decision_and_hold(client: ComputerIdleClient) -> None:
    assert client.sleep_decision(SPACE, BASE, env={}, now_ms=NOW_MS)["action"] == "sleep"
    held = client.sleep_decision(
        SPACE, {**BASE, "holdingRunStatus": "running"}, env={}, now_ms=NOW_MS
    )
    assert held["action"] == "hold" and held["reason"] == "computer_run"
    not_due = client.sleep_decision(
        SPACE, {**BASE, "lastActivityAtMs": NOW_MS - 1_000}, env={}, now_ms=NOW_MS
    )
    assert not_due["reason"] == "idle_not_due"


def test_wake_decision_legal_states(client: ComputerIdleClient) -> None:
    for state in ("stopped", "suspended", "error"):
        decision = client.wake_decision(SPACE, state, computer_space_id=SPACE)
        assert decision["action"] == "boot"
    assert client.wake_decision(SPACE, "running")["action"] == "already_running"


def test_illegal_wake_refused(client: ComputerIdleClient) -> None:
    for state in ("quarantined", "suspending", "booting", "replaced", "bogus"):
        with pytest.raises(IllegalTransitionError):
            client.wake_decision(SPACE, state, computer_space_id=SPACE)


def test_missing_and_cross_space_refused(client: ComputerIdleClient) -> None:
    with pytest.raises(MissingSpaceError):
        client.idle_config("", env={})
    with pytest.raises(CrossSpaceError):
        client.sleep_decision(
            SPACE, {**BASE, "space_id": "space-b"}, env={}, now_ms=NOW_MS
        )
    with pytest.raises(CrossSpaceError):
        client.wake_decision(SPACE, "suspended", computer_space_id="space-b")


def test_sidecar_unavailable_fails_closed(tmp_path: Path) -> None:
    # Transport to a nonexistent core: typed refusal, no local decision.
    dead = ComputerIdleClient(
        node_oneshot_transport(REPO_ROOT / "sidecar" / "src" / "no-such-core.ts")
    )
    with pytest.raises(SidecarUnavailableError):
        dead.wake_decision(SPACE, "suspended", computer_space_id=SPACE)

    # Registry with a dead sidecar client fails closed on every
    # guarded op and must not suspend/move anything (converged API:
    # decision client injected at construction, no per-call client).
    from src.computer.lease import LeaseError
    from src.dual_engine.computer import ComputerRecoveryClient

    dead_client = ComputerRecoveryClient(
        node_oneshot_transport(REPO_ROOT / "sidecar" / "src" / "no-such-core.ts"))
    registry = ComputerLeaseRegistry(
        str(tmp_path / "leases.db"), clock=lambda: 1_000_000.0,
        client=dead_client)
    try:
        with pytest.raises(LeaseError) as exc:
            registry.acquire(
                company_id="co1", space_id=SPACE, bot_id="bot1",
                backend_kind="sandbox")
        assert exc.value.reason == "sidecar_unavailable"
        with pytest.raises(LeaseError) as exc:
            registry.idle_sweep()
        assert exc.value.reason == "sidecar_unavailable"
    finally:
        registry.close()


def _counting_core(tmp_path: Path, body: str) -> tuple[Path, Path]:
    """A real Node one-shot core whose invocations are counted on disk.

    This stubs only the transport peer to reproduce the CI stdin race
    deterministically; no judgement logic is mocked -- the retry under
    test is ``node_oneshot_transport`` itself.
    """
    counter = tmp_path / "invocations.txt"
    core = tmp_path / "counting-core.ts"
    core.write_text(
        'import { appendFileSync, readFileSync } from "node:fs";\n'
        f'appendFileSync({str(counter)!r}, "x");\n'
        'const n = readFileSync(' + repr(str(counter)) + ', "utf8").length;\n'
        + body
    )
    return core, counter


def test_oneshot_transport_retries_stdin_eagain(tmp_path: Path) -> None:
    # CI shard5 (run 51749104852): the core's readFileSync(0) raced a
    # non-blocking stdin pipe and returned this exact envelope before
    # ever seeing the request. The pure one-shot call must be retried.
    core, counter = _counting_core(
        tmp_path,
        'if (n === 1) {\n'
        '  process.stdout.write(JSON.stringify({ ok: false, error: {\n'
        '    name: "Error",\n'
        '    message: "EAGAIN: resource temporarily unavailable, read",\n'
        '  } }));\n'
        '  process.exitCode = 1;\n'
        '} else {\n'
        '  process.stdout.write(JSON.stringify({ ok: true, result: { n } }));\n'
        '}\n',
    )
    transport = node_oneshot_transport(core)
    assert transport({"method": "sleep_decision"}) == {
        "ok": True, "result": {"n": 2}}
    assert counter.read_text() == "xx"


def test_oneshot_transport_does_not_retry_domain_refusal(tmp_path: Path) -> None:
    core, counter = _counting_core(
        tmp_path,
        'process.stdout.write(JSON.stringify({ ok: false, error: {\n'
        '  name: "IllegalTransitionError", message: "illegal wake" } }));\n'
        'process.exitCode = 1;\n',
    )
    transport = node_oneshot_transport(core)
    response = transport({"method": "wake_decision"})
    assert response["ok"] is False
    assert response["error"]["name"] == "IllegalTransitionError"
    assert counter.read_text() == "x"


def test_oneshot_transport_persistent_eagain_fails_closed(tmp_path: Path) -> None:
    core, counter = _counting_core(
        tmp_path,
        'process.stdout.write(JSON.stringify({ ok: false, error: {\n'
        '  name: "Error",\n'
        '  message: "EAGAIN: resource temporarily unavailable, read" } }));\n'
        'process.exitCode = 1;\n',
    )
    transport = node_oneshot_transport(core)
    response = transport({"method": "sleep_decision"})
    # Budget spent: the EAGAIN envelope surfaces (unwrap raises
    # ComputerContractError) instead of looping forever or deciding
    # locally.
    assert response["ok"] is False
    assert "EAGAIN" in response["error"]["message"]
    assert len(counter.read_text()) == 5
