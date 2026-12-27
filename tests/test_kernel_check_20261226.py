"""kernel-check guards: lifecycle gate + registry residual shapes
fail closed, never crash, never fake servable/present."""
from types import SimpleNamespace as NS

import pytest

from src.kernels import _registry as reg
from src.kernels._base import (
    Kernel,
    KernelLifecycle,
    KernelNotServableError,
    KernelStateError,
    assert_servable,
    is_servable,
)


def test_string_paused_stopped_close_the_gate():
    for value in ("paused", "stopped", " PAUSED ", "Stopped"):
        assert is_servable(NS(lifecycle=value)) is False
    for value in ("ready", "uninitialized", "initializing"):
        assert is_servable(NS(lifecycle=value)) is True
    with pytest.raises(KernelNotServableError):
        assert_servable(NS(lifecycle="paused"), "publish")


def test_garbage_lifecycle_closes_gate_missing_stays_open():
    for value in (["paused"], {"x": 1}, 123, object(), "banana", ""):
        assert is_servable(NS(lifecycle=value)) is False
    # Deliberate hole kept: no lifecycle / None reads uninitialized.
    assert is_servable(NS()) is True
    assert is_servable(NS(lifecycle=None)) is True
    assert is_servable(None) is True

    class Bad:
        @property
        def lifecycle(self):
            raise RuntimeError("boom")

    assert is_servable(Bad()) is False


def test_pause_resume_judge_string_lifecycle():
    kernel = Kernel()
    kernel.lifecycle = "ready"
    kernel.pause()
    assert kernel.lifecycle is KernelLifecycle.PAUSED
    kernel.lifecycle = "paused"
    kernel.resume()
    assert kernel.lifecycle is KernelLifecycle.READY
    kernel.lifecycle = ["paused"]
    with pytest.raises(KernelStateError):
        kernel.pause()
    with pytest.raises(KernelStateError):
        kernel.resume()


def test_get_entry_garbage_name_reads_missing():
    for name in (["security"], {"a": 1}, 123, None, "", " security "):
        assert reg.get_entry(name) is None
    assert reg.get_entry("security") is not None


def test_kernel_entry_direct_garbage_refused():
    with pytest.raises((TypeError, ValueError)):
        reg.KernelEntry(["x"], NS, None, None, lambda: None)
    with pytest.raises((TypeError, ValueError)):
        reg.KernelEntry("x", "notaclass", None, None, lambda: None)
    with pytest.raises((TypeError, ValueError)):
        reg.KernelEntry("x", NS, None, 123, lambda: None)
    with pytest.raises((TypeError, ValueError)):
        reg.KernelEntry("x", NS, None, None, "notcallable")
    with pytest.raises((TypeError, ValueError)):
        reg.KernelEntry("x", NS, None, None, lambda: None,
                        reason=["r"])


class _Cls:
    pass


class _Entry:
    def __init__(self, name, reason="", inst=None, boom=False):
        self.name = name
        self.target_class = _Cls
        self.reason = reason
        self._inst = inst
        self._boom = boom

    def accessor(self):
        if self._boom:
            raise RuntimeError("accessor boom")
        return self._inst


def test_snapshot_gap_drive_skip_junk_rows(monkeypatch):
    entries = [
        "junk",
        _Entry(["x"], inst=NS(lifecycle=KernelLifecycle.READY)),
        _Entry("memory", inst=NS(lifecycle=KernelLifecycle.READY,
                                 initialize=lambda: None)),
        _Entry("context", reason="factory only"),
    ]
    monkeypatch.setattr(reg, "KERNEL_ENTRIES", entries)
    snap = reg.snapshot()
    assert set(snap) == {"memory", "context"}
    assert reg.uninitialized_but_present() == []
    out = reg.initialize_all()
    assert out["no_canonical_instance"] == ["context"]
    assert out["errors"] == []


def test_accessor_and_lifecycle_explosions_are_honest(monkeypatch):
    class BadLifecycle:
        @property
        def lifecycle(self):
            raise RuntimeError("lifecycle boom")

    entries = [
        _Entry("memory", boom=True),
        _Entry("event", inst=BadLifecycle()),
    ]
    monkeypatch.setattr(reg, "KERNEL_ENTRIES", entries)
    snap = reg.snapshot()
    assert snap["memory"]["has_instance"] is False
    assert "accessor" in snap["memory"]["reason"]
    assert snap["event"]["has_instance"] is True
    assert snap["event"]["lifecycle"] is None
    assert reg.uninitialized_but_present() == ["event"]
    out = reg.initialize_all()
    assert out["errors"] and out["errors"][0]["name"] == "memory"


def test_gateway_drive_accessor_and_lifecycle_garbage(monkeypatch):
    import src.gateway.kernels as gw
    from fastapi import HTTPException

    class BoomEntry:
        reason = ""

        def accessor(self):
            raise RuntimeError("accessor boom")

    monkeypatch.setattr(gw, "get_entry", lambda name: BoomEntry())
    with pytest.raises(HTTPException) as exc:
        gw._drive_kernel_lifecycle("memory", "pause")
    assert exc.value.status_code == 409

    class GarbageInst:
        lifecycle = ["paused"]

        def pause(self):
            self.lifecycle = {"x": 1}

    class OkEntry:
        reason = ""

        def accessor(self):
            return GarbageInst()

    monkeypatch.setattr(gw, "get_entry", lambda name: OkEntry())
    out = gw._drive_kernel_lifecycle("memory", "pause")
    assert out["lifecycle"] is None
