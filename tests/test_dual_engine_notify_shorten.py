"""Dual-engine notify shorten core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.notify_shorten as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_shorten_through_ts_core(ts_core):
    from src.tasks.notify_text import shorten_text

    assert shorten_text("  a   b  c ", 10) == "a b c"
    assert shorten_text("abcdef", 4) == "abc…"
    assert shorten_text(None, 4) == ""
    assert shorten_text("ab cd", 4) == "ab…"
    assert shorten_text("x" * 100, 60) == "x" * 59 + "…"
    assert shorten_text("abcdef", 0) == "abcde…"
    assert shorten_text("abcdef", 1) == "…"
    assert shorten_text("ab", 4.5) == "ab"
    with pytest.raises(TypeError):
        shorten_text("abcdef", 4.5)
    with pytest.raises(TypeError):
        shorten_text("ab", "4")


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.notify_shorten as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.tasks.notify_text import shorten_text

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        shorten_text("report", 10)
