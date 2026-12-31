"""Dual-engine utf16 slice core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.utf16_slice as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_utf16_through_ts_core(ts_core):
    from src.integrations.openclaw.utf16_slice import (
        avoid_trailing_high_surrogate_break,
        slice_utf16_safe,
        truncate_utf16_safe,
        truncate_with_marker,
    )

    assert avoid_trailing_high_surrogate_break("a\U0001f916b", 0, 2) == 1
    assert avoid_trailing_high_surrogate_break("\U0001f916b", 0, 1) == 2
    assert slice_utf16_safe("hello world", -5) == "world"
    assert slice_utf16_safe("\U0001f468\U0001f469", 1, 3) == ""
    assert truncate_utf16_safe("hello world", 5.7) == "hello"
    assert truncate_utf16_safe("\U0001f468\U0001f469", 1) == ""
    assert truncate_with_marker(
        "hello   world", 9, marker="...", reserve=3, trim_end=True
    ) == "hello..."
    with pytest.raises(OverflowError):
        truncate_utf16_safe("hello", float("inf"))


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.utf16_slice as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.integrations.openclaw.utf16_slice import truncate_utf16_safe

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        truncate_utf16_safe("hello world", 5)
