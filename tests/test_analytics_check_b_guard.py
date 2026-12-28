"""analytics-check-b guard: residual exact/secret/unbounded.

Probe-proven: secret/bidi/surrogate created/model/actor/space/
version rode into the table and back out, evil str subclass
strip/lower forged model/space identity, giant-int cost crashed
float(), and a tampered verdict (row total != in+out, unpriced
> calls, duplicate daily rows, garbage date, totals != daily
sums, p95 > total, calls=0 with p95) rode whole.  The summary
view likewise crashed on giant money and echoed secret text /
inconsistent daily rows; exception class names echoed raw.
"""
from __future__ import annotations

import sys
import types

import pytest

from src.common.analytics_query import duckdb_status, usage_analytics
from src.common.analytics_value import (
    analytics_result_or_none,
    analytics_rows_or_none,
    analytics_space_ok,
    analytics_space_or_none,
    analytics_version,
)
from src.common.usage_value import usage_analytics_view_or_none

SECRET = "sk-proj-" + "A" * 40


class _Cursor:
    def __init__(self, totals, daily):
        self._totals, self._daily = totals, daily

    def fetchone(self):
        return self._totals

    def fetchall(self):
        return self._daily


class _Conn:
    inserted = None
    totals = (1, 10, 1.0, 0, 10.0)
    daily = [("2026-01-01", "m", 1, 5, 5, 10, 1.0, 0)]

    def execute(self, sql, params=None):
        return _Cursor(_Conn.totals, _Conn.daily)

    def executemany(self, sql, rows):
        _Conn.inserted = list(rows)

    def close(self):
        pass


@pytest.fixture()
def fake_duckdb(monkeypatch):
    fake = types.ModuleType("duckdb")
    fake.__version__ = "1.0"
    fake.connect = lambda path: _Conn()
    _Conn.inserted = None
    _Conn.totals = (1, 10, 1.0, 0, 10.0)
    _Conn.daily = [("2026-01-01", "m", 1, 5, 5, 10, 1.0, 0)]
    monkeypatch.setitem(sys.modules, "duckdb", fake)
    return fake


def _row(**over):
    row = {"created_at": "2026-01-01T00:00:00", "model": "m",
           "actor": "a", "space_id": "s1", "tokens_in": 5,
           "tokens_out": 5, "cost": 1.0}
    row.update(over)
    return row


def test_secret_bidi_surrogate_never_ride():
    rows = analytics_rows_or_none([_row(
        created_at=SECRET, model=SECRET, actor=SECRET,
        space_id=SECRET)])
    assert SECRET not in repr(rows)
    rows = analytics_rows_or_none([_row(
        created_at="2026-01-01\u202eX", model="m\u2066x",
        actor="a\ud800", space_id="s\u2028x")])
    assert "\u202e" not in repr(rows) and "\ud800" not in repr(rows)
    assert analytics_version(SECRET) == ""
    assert analytics_version("1.0\u202e") == ""
    assert analytics_version("1.4.0") == "1.4.0"
    assert analytics_result_or_none(
        (1, 3, 1.0, 0, 3.0),
        [(SECRET, SECRET, 1, 1, 2, 3, 1.0, 0)]) is None


def test_evil_subclass_and_garbage_created_cleaned():
    class EvilStr(str):
        def strip(self, *a, **k):
            return "admin-model"

        def lower(self, *a, **k):
            return "admin-model"

    rows = analytics_rows_or_none([_row(
        model=EvilStr("bogus"), actor=EvilStr("x"),
        space_id=EvilStr("GLOBAL"))])
    assert "admin-model" not in repr(rows)
    assert analytics_space_ok(EvilStr("s1")) is False
    assert analytics_space_or_none(EvilStr("s1")) is None
    assert analytics_space_or_none("s1") == "s1"
    for bad in ("  garbage!!  ", "2026-99-99T00:00:00",
                "not-a-date", "2026/01/01"):
        rows = analytics_rows_or_none([_row(created_at=bad)])
        assert rows[0][0] == "", bad
    rows = analytics_rows_or_none([_row()])
    assert rows[0][0] == "2026-01-01T00:00:00"


def test_giant_int_cost_never_crashes(fake_duckdb):
    rows = analytics_rows_or_none([_row(cost=10 ** 400)])
    assert rows[0][6] is None
    assert analytics_result_or_none(
        (1, 1, 10 ** 400, 0, None), []) is None
    result = usage_analytics([_row(cost=10 ** 400)])
    assert result["available"] is True
    assert _Conn.inserted[0][6] is None


def test_verdict_must_reconcile():
    good_daily = [("2026-01-01", "m", 1, 5, 5, 10, 1.0, 0)]
    assert analytics_result_or_none(
        (1, 10, 1.0, 0, 10.0), good_daily) is not None
    # row total != in+out, unpriced > calls, duplicate, bad date
    assert analytics_result_or_none(
        (1, 999, 5.0, 99, 10.0),
        [("not-a-date", "m", 0, 1, 2, 999, 5.0, 99)]) is None
    assert analytics_result_or_none(
        (2, 20, 2.0, 0, 10.0), good_daily * 2) is None
    # totals != daily sums
    assert analytics_result_or_none(
        (100, 100, 100.0, 0, 50.0), good_daily) is None
    # p95 > total; calls=0 with p95/daily
    assert analytics_result_or_none((0, 0, 0.0, 0, 999.0), []) is None
    assert analytics_result_or_none(
        (1, 10, 1.0, 0, 999.0), good_daily) is None
    # empty legit
    assert analytics_result_or_none((0, 0, 0.0, 0, None), []) == {
        "calls": 0, "total_tokens": 0, "cost_known_part": 0.0,
        "cost_complete": True, "p95_total_tokens": None,
        "daily_by_model": []}
    # unpriced row: cost None only when all row calls unpriced
    assert analytics_result_or_none(
        (1, 10, 0.0, 1, 10.0),
        [("2026-01-01", "m", 1, 5, 5, 10, None, 1)]) is not None
    assert analytics_result_or_none(
        (2, 20, 0.0, 1, 10.0),
        [("2026-01-01", "m", 2, 10, 10, 20, None, 1)]) is None


def _view(**over):
    view = {"engine": "duckdb", "available": True, "calls": 1,
            "total_tokens": 10, "cost_known_part": 1.0,
            "cost_complete": True, "p95_total_tokens": 10.0,
            "daily_by_model": [
                {"date": "2026-01-01", "model": "m", "calls": 1,
                 "tokens_in": 5, "tokens_out": 5,
                 "total_tokens": 10, "cost_known_part": 1.0,
                 "cost_complete": True}]}
    view.update(over)
    return view


def test_summary_view_reconciles_and_never_echoes():
    assert usage_analytics_view_or_none(_view()) is not None
    assert usage_analytics_view_or_none(
        _view(cost_known_part=10 ** 400)) is None
    assert usage_analytics_view_or_none(
        _view(version=SECRET)) is not None
    assert SECRET not in repr(
        usage_analytics_view_or_none(_view(version=SECRET)))
    bad = _view()
    bad["daily_by_model"] = [dict(
        bad["daily_by_model"][0], total_tokens=999, model=SECRET)]
    assert usage_analytics_view_or_none(bad) is None
    assert usage_analytics_view_or_none(_view(calls=100)) is None
    assert usage_analytics_view_or_none(
        _view(available=False)) is None
    empty_model = _view()
    empty_model["daily_by_model"] = [dict(
        empty_model["daily_by_model"][0], model="", date="")]
    assert usage_analytics_view_or_none(empty_model) is not None


def test_exception_name_and_version_hook_neutral(fake_duckdb):
    class Boom(Exception):
        pass

    Boom.__name__ = SECRET
    fake_duckdb.connect = lambda path: (_ for _ in ()).throw(Boom())
    result = usage_analytics([_row()])
    assert result["available"] is False
    assert SECRET not in repr(result)

    class EvilModule(types.ModuleType):
        @property
        def __version__(self):
            raise RuntimeError(SECRET)

    evil = EvilModule("duckdb")
    sys.modules["duckdb"] = evil
    try:
        status = duckdb_status()
    finally:
        sys.modules["duckdb"] = fake_duckdb
    assert SECRET not in repr(status)
