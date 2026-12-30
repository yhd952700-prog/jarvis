"""deadline-check-b guards: residual deadline verdict/contract shapes."""
from datetime import datetime, timezone

import pytest

SECRET = {"api_key": "SECRET123"}


def test_global_legacy_deadline_verdict_shapes(monkeypatch):
    from src.common import global_legacy as gl

    monkeypatch.setattr(
        gl, "parse_iso",
        lambda v: datetime(2026, 1, 1, tzinfo=timezone.utc) if v else None)
    for verdict in ({"deadline_us": SECRET}, {"deadline_us": 10 ** 30},
                    {"deadline_us": "123"}, {"deadline_us": True},
                    {"deadline_us": 1.5}, "x", {}):
        monkeypatch.setattr(gl, "_judge", lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as caught:
            gl.legacy_deadline("2026-01-01")
        assert "SECRET123" not in str(caught.value)
    monkeypatch.setattr(gl, "_judge", lambda m, p: {"deadline_us": None})
    assert gl.legacy_deadline("2026-01-01") is None
    base_us = int(datetime(2026, 1, 31, tzinfo=timezone.utc).timestamp()
                  * 1_000_000)
    monkeypatch.setattr(
        gl, "_judge", lambda m, p: {"deadline_us": base_us})
    assert gl.legacy_deadline("2026-01-01") == datetime(
        2026, 1, 31, tzinfo=timezone.utc)

    seen = {}
    monkeypatch.setattr(
        gl, "_judge",
        lambda m, p: seen.update(p) or {"visible": "false"})
    assert gl.legacy_visible(SECRET, "2026-01-01") is False
    assert seen["claimed"] is False  # container space never claims
    assert gl.legacy_visible("space-x", "2026-01-01") is False
    assert seen["claimed"] is True
    # garbage now reads current time, never crashes
    monkeypatch.setattr(gl, "_judge", lambda m, p: {"visible": True})
    assert gl.legacy_visible("", "2026-01-01", now="x") is True

    for verdict in ({"cutoff_us": SECRET}, {"cutoff_us": 10 ** 30}, "x"):
        monkeypatch.setattr(gl, "_judge", lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as caught:
            gl.legacy_sql_visible_clause("s", "r")
        assert "SECRET123" not in str(caught.value)
    monkeypatch.setattr(
        gl, "_judge", lambda m, p: {"cutoff_us": base_us})
    clause, params = gl.legacy_sql_visible_clause("s", "r", now="x")
    assert "?" in clause and params[0].startswith("2026-01-31")


