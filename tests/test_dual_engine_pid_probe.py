"""Dual-engine 244A: pid-probe judgement TS sole authority."""
from __future__ import annotations

import os

import pytest

from src.common.pid_probe import pid_is_alive
from src.dual_engine.pid_probe_judgement import build_request


def test_contract_shape():
    request = build_request("pid_probe", "global_legacy",
                            {"phase": "le"})
    assert request["method"] == "pid_probe"
    assert request["space_id"] == "global_legacy"


def test_non_positive_and_self(monkeypatch):
    calls = []
    monkeypatch.setattr(os, "kill",
                        lambda pid, sig: calls.append(pid))
    assert pid_is_alive(0) is False
    assert pid_is_alive(-7) is False
    assert pid_is_alive(os.getpid()) is True
    assert calls == []


def test_posix_probe_outcomes(monkeypatch):
    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    assert pid_is_alive(424242) is True

    def lookup(pid, sig):
        raise ProcessLookupError(3, "no such process")

    monkeypatch.setattr(os, "kill", lookup)
    assert pid_is_alive(424242) is False

    def denied(pid, sig):
        raise PermissionError(1, "not permitted")

    monkeypatch.setattr(os, "kill", denied)
    assert pid_is_alive(424242) is True

    def weird(pid, sig):
        raise TypeError("bad pid shape")

    monkeypatch.setattr(os, "kill", weird)
    with pytest.raises(TypeError, match="bad pid shape"):
        pid_is_alive(424242)


def test_evil_pid_comparison_propagates(monkeypatch):
    class Evil:
        def __le__(self, other):
            raise RuntimeError("evil le")

    with pytest.raises(RuntimeError, match="evil le"):
        pid_is_alive(Evil())  # type: ignore[arg-type]
