"""Kernels-transition judgement sole authority is
the TS core (dual278 A): Kernel.pause/resume judge
through sidecar/src/kernels-transition-judgement.ts
via the resident test transport injected in
conftest; only typed facts cross IPC (lifecycle
value and error text stay local) and a core outage
fails closed before any state change."""
from __future__ import annotations

import pytest

import src.dual_engine.kernels_transition_judgement as contract
from src.kernels._base import (
    Kernel,
    KernelLifecycle,
    KernelStateError,
)


def _kernel(state):
    k = Kernel()
    k.lifecycle = state
    return k


def test_pause_legal_states():
    for state in (KernelLifecycle.READY,
                  KernelLifecycle.UNINITIALIZED):
        k = _kernel(state)
        k.pause()
        assert k.lifecycle is KernelLifecycle.PAUSED


def test_pause_illegal_states():
    for state in (KernelLifecycle.PAUSED,
                  KernelLifecycle.STOPPED,
                  KernelLifecycle.INITIALIZING,
                  KernelLifecycle.ERROR, None, "ready"):
        k = _kernel(state)
        with pytest.raises(KernelStateError) as exc:
            k.pause()
        assert str(exc.value) == f"cannot pause from {state}"
        assert k.lifecycle is state


def test_resume_legal_and_illegal():
    k = _kernel(KernelLifecycle.PAUSED)
    k.resume()
    assert k.lifecycle is KernelLifecycle.READY
    for state in (KernelLifecycle.READY,
                  KernelLifecycle.UNINITIALIZED,
                  KernelLifecycle.STOPPED, None, "paused"):
        k = _kernel(state)
        with pytest.raises(KernelStateError) as exc:
            k.resume()
        assert str(exc.value) == f"cannot resume from {state}"
        assert k.lifecycle is state


def test_pause_equality_probe_preserved():
    # Old pause used tuple membership (equality), old
    # resume used identity; both quirks stay.
    class _EqReady:
        def __eq__(self, other):
            return other is KernelLifecycle.READY

        def __hash__(self):
            return 1

    k = _kernel(_EqReady())
    k.pause()
    assert k.lifecycle is KernelLifecycle.PAUSED

    class _EqPaused:
        def __eq__(self, other):
            return other is KernelLifecycle.PAUSED

        def __hash__(self):
            return 2

    k = _kernel(_EqPaused())
    with pytest.raises(KernelStateError):
        k.resume()


def test_space_claim_refused():
    with pytest.raises(contract.KernelsTransitionRefusalError):
        contract.judge(
            "transition", contract.GLOBAL_SPACE,
            {"action": "pause", "in_legal_set": True,
             "space_id": "other"})


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.KernelsTransitionContractError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    k = _kernel(KernelLifecycle.READY)
    with pytest.raises(contract.KernelsTransitionContractError):
        k.pause()
    assert k.lifecycle is KernelLifecycle.READY
