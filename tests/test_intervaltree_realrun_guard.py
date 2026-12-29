"""Guard: interval_overlap delegates to real intervaltree, fail-closed."""
import pytest

pytest.importorskip("intervaltree")

from src.common.interval_overlap import (
    overlapping,
    overlaps_any,
    point_hits,
)

EVENTS = [(9, 10, "会议"), (10, 11, "健身"), (9.5, 10.5, "重叠")]


def test_overlapping_real_library():
    assert overlapping(EVENTS, 9.75, 10.25) == [
        (9, 10, "会议"),
        (9.5, 10.5, "重叠"),
        (10, 11, "健身"),
    ]
    assert overlapping(EVENTS, 11, 12) == []


def test_point_and_any_real_library():
    # Half-open [begin, end): 10:00 hits 健身/重叠, not 会议.
    assert point_hits(EVENTS, 10) == [(9.5, 10.5, "重叠"), (10, 11, "健身")]
    assert overlaps_any(EVENTS, 10.5, 11) is True
    assert overlaps_any(EVENTS, 11, 12) is False


def test_garbage_none():
    assert overlapping(None, 1, 2) is None
    assert overlapping([(2, 1, "x")], 1, 2) is None
    assert overlapping(EVENTS, 2, 1) is None
    assert overlapping([("a", "b", "x")], 1, 2) is None
    assert point_hits(None, 1) is None
    assert overlaps_any("nope", 1, 2) is None
