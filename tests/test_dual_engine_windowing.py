"""Dual-engine 239A: sliding window judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.windowing import WindowingError, sliding_windows
from src.dual_engine.windowing_judgement import build_request


def test_contract_shape():
    request = build_request("windowing", "global_legacy",
                            {"phase": "size"})
    assert request["method"] == "windowing"
    assert request["space_id"] == "global_legacy"


def test_complete_windows_only():
    assert list(sliding_windows([1, 2, 3, 4], 3)) == [(1, 2, 3), (2, 3, 4)]
    assert list(sliding_windows([1, 2, 3, 4, 5], 3, step=2)) == [
        (1, 2, 3), (3, 4, 5)]
    assert list(sliding_windows("abcd", 3)) == [
        ("a", "b", "c"), ("b", "c", "d")]
    assert list(sliding_windows([1, 2], 3)) == []
    assert list(sliding_windows([], 2)) == []
    assert list(sliding_windows([1, None, 3], 2)) == [(1, None), (None, 3)]


def test_generator_streams_lazily():
    pulled = []

    def gen():
        for value in [1, 2, 3]:
            pulled.append(value)
            yield value

    windows = sliding_windows(gen(), 2)
    assert pulled == []
    assert next(windows) == (1, 2)
    assert list(windows) == [(2, 3)]


def test_invalid_gates_fail_closed_at_call_site():
    for size in (0, -1, True, 1.5, "2", None):
        with pytest.raises(WindowingError, match="窗口大小须正整数"):
            sliding_windows([1, 2, 3], size)
    for step in (0, -1, True, 1.5, "1", None):
        with pytest.raises(WindowingError, match="窗口步长须正整数"):
            sliding_windows([1, 2, 3], 2, step=step)
    for items in (None, 42, b"abc", bytearray(b"abc"), {"a": 1}):
        with pytest.raises(WindowingError):
            sliding_windows(items, 2)
