"""Dual-engine selfupgrade state core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.selfupgrade_state import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.selfupgrade_state as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_state_machine_through_ts_core(ts_core, tmp_path):
    from src.selfupgrade.state import StateStore

    store = StateStore(tmp_path / "broker")
    snap = store.load()
    assert snap.state == "IDLE"
    store.failure(snap, "fail-1")
    assert (snap.state, snap.consecutive_failures) == ("FAILED", 1)
    store.failure(snap, "fail-2")
    store.failure(snap, "fail-3")
    assert (snap.state, snap.consecutive_failures) == ("LOCKED", 3)
    store.unlock(snap, "Boss 手动解锁")
    assert (snap.state, snap.consecutive_failures, snap.last_error) == (
        "IDLE", 0, "")
    with pytest.raises(ValueError, match="解锁必须写明理由"):
        store.unlock(snap, "   ")
    store.enter(snap, "PREFLIGHT", "candidate=x")
    assert snap.state == "PREFLIGHT"
    assert snap.last_error == "candidate=x"
    store.enter(snap, "GATES")
    assert snap.last_error == "candidate=x"  # empty detail keeps last_error
    with pytest.raises(ValueError, match="未知状态"):
        store.enter(snap, "BOGUS")
    store.success(snap, "ok")
    assert (snap.state, snap.consecutive_failures) == ("DONE", 0)


def test_crash_recovery_through_ts_core(ts_core, tmp_path):
    from src.selfupgrade.state import StateStore

    store = StateStore(tmp_path / "broker")
    snap = store.load()
    snap.state = "INSTALL"
    snap.consecutive_failures = 2
    store.save(snap)
    recovered = store.load()
    assert (recovered.state, recovered.consecutive_failures) == ("LOCKED", 3)
    assert "INSTALL" in recovered.last_error


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.selfupgrade_state as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.selfupgrade.state import StateSnapshot, StateStore

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    store = StateStore(tmp_path / "broker")
    snap = StateSnapshot()
    with pytest.raises(SidecarUnavailableError):
        store.failure(snap, "x")
    assert (snap.state, snap.consecutive_failures) == ("IDLE", 0)
    with pytest.raises(SidecarUnavailableError):
        store.enter(snap, "GATES")
    with pytest.raises(SidecarUnavailableError):
        store.success(snap, "x")
    with pytest.raises(SidecarUnavailableError):
        store.unlock(snap, "reason")


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.selfupgrade_state import (
        GLOBAL_SPACE,
        SelfupgradeStateRefusalError,
    )

    with pytest.raises(SelfupgradeStateRefusalError) as caught:
        ts_core.call("success", GLOBAL_SPACE, {
            "selfupgrade_state_space_id": "other-space",
        })
    assert caught.value.reason == "space_mismatch"
