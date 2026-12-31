"""Kernels-snapshot judgement sole authority is the TS
core (dual276 A): registry snapshot / gap judges
through sidecar/src/kernels-snapshot-judgement.ts
via the resident test transport injected in
conftest; only typed facts cross IPC (kernel name,
class name, reason and lifecycle text stay local)
and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.kernels_snapshot_judgement as contract
from src.kernels import _registry as mod
from src.kernels._base import KernelLifecycle


class _Cls:
    pass


class _Inst:
    def __init__(self, lifecycle):
        self.lifecycle = lifecycle


class _Entry:
    def __init__(self, name, reason="", inst=None):
        self.name = name
        self.target_class = _Cls
        self.reason = reason
        self._inst = inst

    def accessor(self):
        return self._inst


def _entries(monkeypatch, entries):
    monkeypatch.setattr(mod, "KERNEL_ENTRIES", entries)


def test_snapshot_present_and_absent(monkeypatch):
    _entries(monkeypatch, [
        _Entry("memory", inst=_Inst(KernelLifecycle.READY)),
        _Entry("context", reason="factory only"),
        _Entry("audit"),
        _Entry("event", inst=_Inst(None)),
        _Entry("trust", inst=_Inst(42)),
    ])
    out = mod.snapshot()
    assert out["memory"] == {
        "name": "memory", "target_class": "_Cls",
        "has_instance": True,
        "lifecycle": KernelLifecycle.READY.value, "reason": ""}
    assert out["context"]["has_instance"] is False
    assert out["context"]["lifecycle"] is None
    assert out["context"]["reason"] == "factory only"
    assert "尚未被创建" in out["audit"]["reason"]
    assert out["event"]["lifecycle"] is None
    assert out["trust"]["lifecycle"] == "42"


def test_gap_inclusion(monkeypatch):
    _entries(monkeypatch, [
        _Entry("memory",
               inst=_Inst(KernelLifecycle.UNINITIALIZED)),
        _Entry("event", inst=_Inst(None)),
        _Entry("audit", inst=_Inst(KernelLifecycle.READY)),
        _Entry("context", reason="factory only"),
    ])
    assert mod.uninitialized_but_present() == ["memory", "event"]


def test_core_unavailable_fails_closed(monkeypatch):
    _entries(monkeypatch, [_Entry("memory", inst=_Inst(None))])

    def _down(*args, **kwargs):
        raise contract.KernelsSnapshotContractError("core down")

    monkeypatch.setattr(contract, "judge", _down)
    with pytest.raises(contract.KernelsSnapshotContractError):
        mod.snapshot()
    with pytest.raises(contract.KernelsSnapshotContractError):
        mod.uninitialized_but_present()


def test_payload_space_claim_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.KernelsSnapshotRefusalError):
        client.call("snapshot", "global_legacy", {
            "phase": "entry", "instance_present": True,
            "space_id": "other-space"})


def test_bad_facts_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.KernelsSnapshotRefusalError):
        client.call("snapshot", "global_legacy", {
            "phase": "lifecycle", "kind": "weird"})
