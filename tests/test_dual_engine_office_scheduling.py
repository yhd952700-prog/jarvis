"""Office-scheduling judgement sole authority is
the TS core (dual212 A): src/office/scheduling.py
judges through
sidecar/src/office-scheduling-judgement.ts via the
resident test transport injected in conftest; only
typed facts (probe outcomes, exact instant
microseconds) cross IPC -- event ids/titles and
owner strings never do -- and a core outage fails
closed."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

import src.dual_engine.office_scheduling_judgement as contract
from src.office import OfficeError
from src.office.scheduling import find_conflicts, find_free_slots

T0 = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)


def _event(eid, start_h, end_h, space="sp1", title="meet"):
    return {"id": eid, "title": title, "space_id": space,
            "start": T0 + timedelta(hours=start_h),
            "end": T0 + timedelta(hours=end_h)}


def test_conflicts_same_space_sorted_cross_space_invisible():
    events = [_event("b", 2, 3), _event("x", 0, 5, space="sp2"),
              _event("a", 1, 2), _event("far", 10, 11)]
    result = find_conflicts(
        events, T0, T0 + timedelta(hours=4), space_id="sp1")
    assert [c["id"] for c in result] == ["a", "b"]
    assert result[0]["title"] == "meet"


def test_buffer_strict_edges_and_zero_length_event():
    events = [_event("edge", 4, 5),
              {"id": "point", "space_id": "sp1",
               "start": T0 + timedelta(hours=2)}]
    # Buffered window [0,4h]: edge event starts exactly
    # at the buffered end -> no conflict; zero-length
    # point inside -> conflict.
    result = find_conflicts(
        events, T0, T0 + timedelta(hours=3), space_id="sp1",
        buffer_minutes=60)
    assert [c["id"] for c in result] == ["point"]


def test_shape_errors_keep_legacy_messages():
    with pytest.raises(OfficeError, match="必须带 space_id"):
        find_conflicts([], T0, T0 + timedelta(hours=1),
                       space_id=" ")
    with pytest.raises(OfficeError, match="带时区"):
        find_conflicts([], datetime(2026, 12, 23, 9),
                       T0 + timedelta(hours=1), space_id="sp1")
    with pytest.raises(OfficeError, match="end 必须晚于 start"):
        find_conflicts([], T0, T0, space_id="sp1")
    with pytest.raises(OfficeError, match="buffer_minutes"):
        find_conflicts([], T0, T0 + timedelta(hours=1),
                       space_id="sp1", buffer_minutes=-1)
    with pytest.raises(OfficeError, match="事件 end 早于 start"):
        find_conflicts([_event("bad", 2, 1)], T0,
                       T0 + timedelta(hours=4), space_id="sp1")


def test_free_slots_stepped_scan():
    events = [_event("busy", 1, 2)]
    slots = find_free_slots(
        events, T0, T0 + timedelta(hours=4), space_id="sp1",
        duration_minutes=60, step_minutes=60, limit=10)
    assert slots == [
        (T0, T0 + timedelta(hours=1)),
        (T0 + timedelta(hours=2), T0 + timedelta(hours=3)),
        (T0 + timedelta(hours=3), T0 + timedelta(hours=4)),
    ]
    with pytest.raises(OfficeError, match="必须为正"):
        find_free_slots([], T0, T0 + timedelta(hours=1),
                        space_id="sp1", duration_minutes=0)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        find_conflicts([], T0, T0 + timedelta(hours=1),
                       space_id="sp1")
