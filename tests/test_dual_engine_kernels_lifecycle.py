"""Kernels-lifecycle judgement sole authority is the TS
core (dual275 A): gateway kernels pause/resume drive
judges through
sidecar/src/kernels-lifecycle-judgement.ts via the
resident test transport injected in conftest; only
typed facts cross IPC (kernel name, reason and
exception text stay local) and a core outage fails
closed before any action runs."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

import src.dual_engine.kernels_lifecycle_judgement as contract
from src.gateway import kernels as mod
from src.kernels._base import KernelStateError


class _Lifecycle:
    value = "paused"


class _Inst:
    lifecycle = _Lifecycle()

    def pause(self):
        pass

    def resume(self):
        raise KernelStateError("cannot resume from paused")


class _Entry:
    def __init__(self, reason=None, inst=None):
        self.reason = reason
        self._inst = inst

    def accessor(self):
        return self._inst


def test_pause_success(monkeypatch):
    monkeypatch.setattr(
        mod, "get_entry", lambda name: _Entry(inst=_Inst()))
    out = mod.post_kernels_pause("memory")
    assert out == {"name": "memory", "lifecycle": "paused",
                   "paused": True}


def test_unknown_factory_and_no_instance(monkeypatch):
    monkeypatch.setattr(mod, "get_entry", lambda name: None)
    with pytest.raises(HTTPException) as err:
        mod.post_kernels_pause("nope")
    assert err.value.status_code == 404
    assert err.value.detail == {
        "error": "unknown_kernel", "name": "nope"}

    monkeypatch.setattr(
        mod, "get_entry",
        lambda name: _Entry(reason="factory only"))
    with pytest.raises(HTTPException) as err:
        mod.post_kernels_resume("context")
    assert err.value.status_code == 409
    assert err.value.detail == {
        "error": "factory_only_no_canonical_instance",
        "name": "context", "reason": "factory only"}

    monkeypatch.setattr(
        mod, "get_entry", lambda name: _Entry(inst=None))
    with pytest.raises(HTTPException) as err:
        mod.post_kernels_pause("memory")
    assert err.value.status_code == 409
    assert err.value.detail["error"] == "no_instance_present"
    assert "尚未启用" in err.value.detail["reason"]


def test_illegal_transition(monkeypatch):
    monkeypatch.setattr(
        mod, "get_entry", lambda name: _Entry(inst=_Inst()))
    with pytest.raises(HTTPException) as err:
        mod.post_kernels_resume("memory")
    assert err.value.status_code == 409
    assert err.value.detail == {
        "error": "illegal_state_transition",
        "name": "memory", "current": "paused",
        "detail": "cannot resume from paused"}


def test_core_unavailable_fails_closed_before_action(monkeypatch):
    calls = []

    class _CountingInst(_Inst):
        def pause(self):
            calls.append(1)

    monkeypatch.setattr(
        mod, "get_entry",
        lambda name: _Entry(inst=_CountingInst()))

    def _down(*args, **kwargs):
        raise contract.KernelsLifecycleContractError("core down")

    monkeypatch.setattr(contract, "judge", _down)
    with pytest.raises(contract.KernelsLifecycleContractError):
        mod.post_kernels_pause("memory")
    assert calls == []


def test_payload_space_claim_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.KernelsLifecycleRefusalError):
        client.call("drive", "global_legacy", {
            "phase": "entry", "action": "pause",
            "entry_present": True, "space_id": "other-space"})
