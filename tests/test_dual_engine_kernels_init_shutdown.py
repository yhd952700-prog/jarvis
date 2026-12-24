"""Kernels init/shutdown judgement sole authority is
the TS core (dual279 A): Kernel.initialize/shutdown
judge through
sidecar/src/kernels-init-shutdown-judgement.ts
via the resident test transport injected in
conftest; only typed facts cross IPC (lifecycle
value never read, never crosses) and a core outage
fails closed before any state change."""
from __future__ import annotations

import pytest

import src.dual_engine.kernels_init_shutdown_judgement as contract
from src.kernels._base import Kernel, KernelLifecycle


def _kernel(state):
    k = Kernel()
    k.lifecycle = state
    return k


def test_initialize_from_any_state():
    for state in (KernelLifecycle.UNINITIALIZED,
                  KernelLifecycle.INITIALIZING,
                  KernelLifecycle.READY,
                  KernelLifecycle.PAUSED,
                  KernelLifecycle.STOPPED,
                  KernelLifecycle.ERROR, None, "paused"):
        k = _kernel(state)
        k.initialize()
        assert k.lifecycle is KernelLifecycle.READY


def test_shutdown_from_any_state():
    for state in (KernelLifecycle.UNINITIALIZED,
                  KernelLifecycle.INITIALIZING,
                  KernelLifecycle.READY,
                  KernelLifecycle.PAUSED,
                  KernelLifecycle.STOPPED,
                  KernelLifecycle.ERROR, None, "ready"):
        k = _kernel(state)
        k.shutdown()
        assert k.lifecycle is KernelLifecycle.STOPPED


def test_lifecycle_never_read():
    # Old initialize/shutdown assigned unconditionally
    # without reading lifecycle; an evil property that
    # raises on read must stay untouched.
    class _Evil(Kernel):
        @property
        def lifecycle(self):
            raise AssertionError("lifecycle read")

        @lifecycle.setter
        def lifecycle(self, value):
            self._stored = value

    k = _Evil.__new__(_Evil)
    k.initialize()
    assert k._stored is KernelLifecycle.READY
    k.shutdown()
    assert k._stored is KernelLifecycle.STOPPED


def test_space_claim_refused():
    with pytest.raises(
            contract.KernelsInitShutdownRefusalError):
        contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "initialize", "space_id": "other"})


def test_bad_action_refused():
    with pytest.raises(
            contract.KernelsInitShutdownRefusalError):
        contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "explode"})


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.KernelsInitShutdownContractError(
            "down")

    monkeypatch.setattr(contract, "default_client", _down)
    k = _kernel(KernelLifecycle.PAUSED)
    with pytest.raises(
            contract.KernelsInitShutdownContractError):
        k.initialize()
    assert k.lifecycle is KernelLifecycle.PAUSED
    with pytest.raises(
            contract.KernelsInitShutdownContractError):
        k.shutdown()
    assert k.lifecycle is KernelLifecycle.PAUSED
