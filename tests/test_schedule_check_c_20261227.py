"""schedule-check-c: office/intel/natural schedule caller shapes."""
from datetime import datetime, timedelta, timezone

import pytest

from src.intel import scheduling as weekly
from src.office import OfficeError
from src.office.scheduling import find_conflicts, find_free_slots
from src.tasks.natural_schedule import (
    NaturalScheduleUnavailable, parse_natural_schedule)

S = datetime(2026, 1, 1, tzinfo=timezone.utc)
E = S + timedelta(hours=2)


def test_office_numeric_and_events_judged():
    for bad in ("5", float("nan"), float("inf"), True, 10 ** 12, ["SECRET"]):
        with pytest.raises(OfficeError) as exc:
            find_conflicts([], S, E, space_id="sp1", buffer_minutes=bad)
        assert "SECRET" not in str(exc.value)
    for kwargs in ({"duration_minutes": "30"},
                   {"duration_minutes": float("inf")},
                   {"duration_minutes": True},
                   {"duration_minutes": 30, "step_minutes": float("nan")},
                   {"duration_minutes": 30, "limit": "3"},
                   {"duration_minutes": 30, "limit": True},
                   {"duration_minutes": 30, "limit": 10 ** 9}):
        with pytest.raises(OfficeError):
            find_free_slots([], S, E, space_id="sp1", **kwargs)
    for bad_events in ("abc", {"a": 1}, 42):
        with pytest.raises(OfficeError):
            find_conflicts(bad_events, S, E, space_id="sp1")
        with pytest.raises(OfficeError):
            find_free_slots(bad_events, S, E, space_id="sp1",
                            duration_minutes=30)


def test_office_conflict_labels_cleaned():
    ev = [{"id": {"x": "SECRET"}, "title": {"y": "SECRET"},
           "space_id": "sp1", "start": S, "end": E},
          {"id": "ok", "title": "T" * 100000,
           "space_id": "sp1", "start": S, "end": E}]
    got = find_conflicts(ev, S, E, space_id="sp1")
    assert "SECRET" not in repr(got)
    assert got[0]["id"] is None and got[0]["title"] == ""
    assert len(got[1]["title"]) <= 500


class _FakeScheduler:
    def __init__(self):
        self.registered = {}
        self.enqueued = []

    def register(self, name, handler):
        self.registered[name] = handler

    def registered_jobs(self):
        return [{"x": "SECRET"}, weekly.WEEKLY_SCAN_JOB]

    def enqueue(self, *args, **kwargs):
        self.enqueued.append((args, kwargs))
        return {"x": "SECRET"}

    def _now(self):
        return "not-a-datetime-SECRET"


def test_intel_weekly_shapes_judged():
    fake = _FakeScheduler()
    assert weekly.register_weekly_jobs(fake) == [weekly.WEEKLY_SCAN_JOB]
    with pytest.raises(ValueError) as exc:
        weekly.register_weekly_jobs({"x": "SECRET"})
    assert "SECRET" not in str(exc.value)
    for fn in (lambda: weekly.next_weekly_run("SECRET"),
               lambda: weekly.weekly_job_key("SECRET"),
               lambda: weekly.seed_weekly_jobs(_FakeScheduler(),
                                              now="SECRET"),
               lambda: weekly.seed_weekly_jobs(_FakeScheduler())):
        with pytest.raises(ValueError) as exc:
            fn()
        assert "SECRET" not in str(exc.value)
    fake = _FakeScheduler()
    fake._now = lambda: S
    assert weekly.seed_weekly_jobs(fake) is None
    assert fake.enqueued and fake.enqueued[0][1]["job_key"]


def test_natural_client_shape_judged():
    for bad_client in ("SECRET", {"x": "SECRET"}, 42):
        with pytest.raises(NaturalScheduleUnavailable) as exc:
            parse_natural_schedule("每分钟", client=bad_client)
        assert "SECRET" not in str(exc.value)
