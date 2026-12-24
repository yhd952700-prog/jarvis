"""Kernels-drive-all judgement sole authority is the
TS core (dual277 A): registry bulk lifecycle drivers
judge through
sidecar/src/kernels-drive-all-judgement.ts via the
resident test transport injected in conftest; only
typed facts cross IPC (kernel name, reason and
exception text stay local) and a core outage fails
closed before any action call."""
from __future__ import annotations

import pytest

import src.dual_engine.kernels_drive_all_judgement as contract
from src.kernels import _registry as mod


class _Inst:
    def __init__(self, fail=None):
        self.calls = []
        self._fail = fail

    def __getattr__(self, name):
        def _run():
            self.calls.append(name)
            if self._fail is not None:
                raise self._fail
        return _run


class _Entry:
    def __init__(self, name, reason="", inst=None):
        self.name = name
        self.reason = reason
        self._inst = inst

    def accessor(self):
        return self._inst


def _entries(monkeypatch, entries):
    monkeypatch.setattr(mod, "KERNEL_ENTRIES", entries)


def test_drive_all_buckets(monkeypatch):
    ok = _Inst()
    bad = _Inst(fail=RuntimeError("boom"))
    _entries(monkeypatch, [
        _Entry("memory", inst=ok),
        _Entry("context", reason="factory only"),
        _Entry("audit"),
        _Entry("event", inst=bad),
    ])
    out = mod.initialize_all()
    assert out == {
        "initialized": ["memory"],
        "skipped_not_present": ["audit"],
        "no_canonical_instance": ["context"],
        "errors": [{"name": "event", "error": "boom"}],
    }
    assert ok.calls == ["initialize"]
    assert bad.calls == ["initialize"]


def test_result_keys_per_action(monkeypatch):
    for fn, key in [
        (mod.initialize_all, "initialized"),
        (mod.shutdown_all, "shutdown"),
        (mod.pause_all, "paused"),
        (mod.resume_all, "resumed"),
    ]:
        _entries(monkeypatch, [_Entry("memory", inst=_Inst())])
        out = fn()
        assert list(out)[0] == key
        assert out[key] == ["memory"]


def test_base_exception_propagates(monkeypatch):
    _entries(monkeypatch, [
        _Entry("memory", inst=_Inst(fail=KeyboardInterrupt())),
    ])
    with pytest.raises(KeyboardInterrupt):
        mod.shutdown_all()


def test_core_unavailable_fails_closed(monkeypatch):
    inst = _Inst()
    _entries(monkeypatch, [_Entry("memory", inst=inst)])

    def _down(*args, **kwargs):
        raise contract.KernelsDriveAllContractError("core down")

    monkeypatch.setattr(contract, "judge", _down)
    with pytest.raises(contract.KernelsDriveAllContractError):
        mod.initialize_all()
    assert inst.calls == []


def test_payload_space_claim_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.KernelsDriveAllRefusalError):
        client.call("drive", "global_legacy", {
            "phase": "entry", "instance_present": True,
            "space_id": "other-space"})


def test_bad_facts_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.KernelsDriveAllRefusalError):
        client.call("drive", "global_legacy", {
            "phase": "result_key", "action": "explode"})
