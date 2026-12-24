"""No-window-flags judgement sole authority is the TS core
(dual262 A): src/desktop/_platform.py judges through
sidecar/src/no-window-flags-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.desktop._platform as platform_mod
import src.dual_engine.no_window_flags_judgement as contract


class _Os:
    def __init__(self, name):
        self.name = name


class _Sub:
    CREATE_NO_WINDOW = 0x08000000


class _SubMissing:
    pass


def test_flag_verdicts(monkeypatch):
    monkeypatch.setattr(platform_mod, "os", _Os("nt"))
    monkeypatch.setattr(platform_mod, "subprocess", _Sub)
    assert platform_mod.no_window_flags() == 0x08000000
    monkeypatch.setattr(platform_mod, "subprocess", _SubMissing)
    assert platform_mod.no_window_flags() == 0
    monkeypatch.setattr(platform_mod, "os", _Os("posix"))
    monkeypatch.setattr(platform_mod, "subprocess", _Sub)
    assert platform_mod.no_window_flags() == 0


def test_probe_errors_propagate(monkeypatch):
    class _EvilName:
        def __eq__(self, other):
            raise RuntimeError("eq boom")

    monkeypatch.setattr(platform_mod, "os", _Os(_EvilName()))
    with pytest.raises(RuntimeError, match="eq boom"):
        platform_mod.no_window_flags()

    class _EvilSub:
        @property
        def CREATE_NO_WINDOW(self):
            raise KeyboardInterrupt

    monkeypatch.setattr(platform_mod, "os", _Os("nt"))
    monkeypatch.setattr(platform_mod, "subprocess", _EvilSub())
    with pytest.raises(KeyboardInterrupt):
        platform_mod.no_window_flags()


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    monkeypatch.setattr(platform_mod, "os", _Os("posix"))
    with pytest.raises(contract.SidecarUnavailableError):
        platform_mod.no_window_flags()
