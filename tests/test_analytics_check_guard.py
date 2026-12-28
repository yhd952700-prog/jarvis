"""analytics-check guard: duckdb usage analytics input shapes.

Probe-proven defects: container/secret repr inserted into the
analytics table and echoed as version/space_id, bool/negative/
string/float-truncated/huge tokens, NaN/negative/string cost,
bare-string rows crashing with exception echo, evil __str__
secret in the failure reason, unbounded row insert.
"""
from __future__ import annotations

import sys
import types

import pytest

from src.common.analytics_query import duckdb_status, usage_analytics


class _Cursor:
    def __init__(self, totals, daily):
        self._totals = totals
        self._daily = daily

    def fetchone(self):
        return self._totals

    def fetchall(self):
        return self._daily


class _Conn:
    inserted = None
    params = None
    totals = (1, 10, 1.0, 0, 10.0)
    daily = [("2026-01-01", "m", 1, 5, 5, 10, 1.0, 0)]

    def execute(self, sql, params=None):
        _Conn.params = params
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
    _Conn.params = None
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


def test_container_secret_never_inserted_or_echoed(fake_duckdb):
    fake_duckdb.__version__ = {"api_key": "SECRETVER"}
    assert "SECRETVER" not in repr(duckdb_status())
    result = usage_analytics([_row(
        created_at={"api_key": "S1"}, model=["S2"],
        actor={"x": "S3"}, space_id=["s1"])],
        space_id={"api_key": "SSPACE"})
    assert result["available"] is False
    assert "SSPACE" not in repr(result)
    result = usage_analytics([_row(
        created_at={"api_key": "S1"}, model=["S2"],
        actor={"x": "S3"}, space_id=["s1"])])
    assert result["available"] is True
    assert not any("S1" in repr(r) or "S2" in repr(r)
                   or "S3" in repr(r) for r in _Conn.inserted)


def test_token_and_cost_garbage_cleaned(fake_duckdb):
    usage_analytics([
        _row(tokens_in=True, tokens_out=-50, cost=float("nan")),
        _row(tokens_in=1.9, tokens_out="7", cost="2.5"),
        _row(tokens_in=10 ** 30, tokens_out=0, cost=-5),
        _row(tokens_in=5.0, tokens_out=5, cost=None),
    ])
    assert _Conn.inserted[0][4:] == (0, 0, None)
    assert _Conn.inserted[1][4:] == (0, 0, None)
    assert _Conn.inserted[2][4:] == (0, 0, None)
    assert _Conn.inserted[3][4:] == (5, 5, None)


def test_bare_string_dict_none_rows_fail_closed(fake_duckdb):
    for rows in ("abc", {"a": 1}, None, 42):
        result = usage_analytics(rows)
        assert result["available"] is False
        assert "AttributeError" not in result["reason"]
    result = usage_analytics([_row(), "junk", 42])
    assert result["available"] is True
    assert len(_Conn.inserted) == 1


def test_evil_str_secret_not_in_reason(fake_duckdb):
    class EvilStr(str):
        def __str__(self):
            raise RuntimeError("SECRET_EVIL")

    result = usage_analytics([_row(model=EvilStr("m"))])
    assert "SECRET_EVIL" not in repr(result)


def test_unbounded_rows_refused(fake_duckdb):
    result = usage_analytics([_row()] * 1_000_001)
    assert result["available"] is False
    assert _Conn.inserted is None


def test_tampered_duckdb_output_fail_closed(fake_duckdb):
    _Conn.totals = ({"api_key": "S"}, -5, float("nan"), 0, -1)
    assert usage_analytics([_row()])["available"] is False
    _Conn.totals = (1, 10, 1.0, 0, 10.0)
    _Conn.daily = [("2026-01-01", {"api_key": "S"}, 1, 5, 5,
                    10, 1.0, 0)]
    result = usage_analytics([_row()])
    assert result["available"] is False
    assert "api_key" not in repr(result)
    _Conn.daily = [("2026-01-01", "m", 1, 5, 5, 10, 1.0, 0)] * 10001
    assert usage_analytics([_row()])["available"] is False


def test_legit_rows_unchanged(fake_duckdb):
    result = usage_analytics([_row()], space_id="s1")
    assert result["available"] is True
    assert result["calls"] == 1
    assert result["space_id"] == "s1"
    assert _Conn.inserted[0][:4] == (
        "2026-01-01T00:00:00", "m", "a", "s1")
    assert _Conn.params == ["s1"]
