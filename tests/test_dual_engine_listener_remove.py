"""Listener-remove judgement sole authority is the TS core
(dual261 A): src/common/listeners.py judges through
sidecar/src/listener-remove-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.listener_remove_judgement as contract
from src.common.listeners import ListenerRegistryMixin


class _Probe(ListenerRegistryMixin):
    def __init__(self, listeners):
        self._listeners = listeners


def test_remove_verdicts():
    cb = lambda event: None  # noqa: E731
    other = lambda event: None  # noqa: E731
    probe = _Probe([other, cb])
    assert probe.remove_listener(cb) is True
    assert probe._listeners == [other]
    assert probe.remove_listener(cb) is False
    assert probe._listeners == [other]


def test_value_error_subclass_and_other_errors():
    class _SubValueError(ValueError):
        pass

    class _EvilList(list):
        def remove(self, item):
            raise _SubValueError("sub")

    assert _Probe(_EvilList()).remove_listener(object()) is False

    class _BoomList(list):
        def remove(self, item):
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        _Probe(_BoomList()).remove_listener(object())

    class _FatalList(list):
        def remove(self, item):
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        _Probe(_FatalList()).remove_listener(object())


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    cb = lambda event: None  # noqa: E731
    with pytest.raises(contract.SidecarUnavailableError):
        _Probe([cb]).remove_listener(cb)
