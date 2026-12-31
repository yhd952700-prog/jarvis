"""radar-check 2026-12-27 guards: residual radar shapes fail-closed."""
from __future__ import annotations

import pytest

from src.ai import opportunity_radar as radar


def test_ingest_container_text_rejected_neutral(tmp_path):
    store = tmp_path / "radar.json"
    for kwargs in (
        dict(space_id={"api_key": "SECRET"}, kind="price", label="x",
             values=[1, 2, 3]),
        dict(space_id="s1", kind="price", label={"api_key": "SECRET"},
             values=[1, 2, 3]),
        dict(space_id="s1", kind={"x": 1}, label="x", values=[1, 2, 3]),
        dict(space_id="s1", kind="file", label="x",
             file_path={"api_key": "SECRET"}),
        dict(space_id="s1", kind="price", label="x", values=[1, 2, 3],
             favorable={"x": 1}),
    ):
        with pytest.raises(radar.RadarError) as exc:
            radar.ingest_signal(path=store, **kwargs)
        assert "SECRET" not in str(exc.value)
    assert not store.exists()


def test_ingest_series_shape_rejected(tmp_path):
    store = tmp_path / "radar.json"
    for values in ("123", [True, 2, 3], [1, float("nan"), 3],
                   [1, float("inf"), 3], [{"x": 1}, 2, 3], 123):
        with pytest.raises(radar.RadarError):
            radar.ingest_signal(space_id="s1", kind="price", label="x",
                                values=values, path=store)
    assert not store.exists()


def test_ingest_interval_shape_rejected(tmp_path):
    store = tmp_path / "radar.json"
    base = dict(space_id="s1", kind="schedule", label="x", path=store)
    for intervals in (
        "abc",
        [{"start": {"api_key": "SECRET"}, "end": "2026-12-27T10:00:00",
          "label": "a"}],
        [{"start": "2026-12-27T09:00:00", "end": "2026-12-27T10:00:00",
          "label": {"api_key": "SECRET"}}],
    ):
        with pytest.raises(radar.RadarError) as exc:
            radar.ingest_signal(intervals=intervals, **base)
        assert "SECRET" not in str(exc.value)
    assert not store.exists()


def test_store_path_and_save_garbage(tmp_path):
    with pytest.raises(radar.RadarError):
        radar._store_path({"api_key": "SECRET"})
    with pytest.raises(radar.RadarError):
        radar._save("abc", tmp_path / "r.json")
    with pytest.raises(radar.RadarError):
        radar._save({"findings": "abc"}, tmp_path / "r.json")


def test_fingerprint_garbage(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    assert radar._fingerprint({"api_key": "SECRET"}, "s1") is None
    assert radar._fingerprint(str(target), "s1", hasher="nope") is None
    assert radar._fingerprint(
        str(target), "s1",
        hasher=lambda p, space_id=None: {"api_key": "SECRET"}) is None
    assert radar._fingerprint(
        str(target), "s1",
        hasher=lambda p, space_id=None: "abc123") == "abc123"


def test_outcome_tamper_fail_closed(monkeypatch):
    signal = {"id": "1", "space_id": "s1", "kind": "file", "label": "x",
              "file_path": "", "fingerprint": None}
    for outcome in (
        "garbage",
        {"verdict_code": "false", "plan_code": 0},
        {"verdict_code": True, "plan_code": 0},
        {"verdict_code": 99, "plan_code": 0},
        {"verdict_code": 1, "plan_code": {"x": 1}},
        {"verdict_code": 1, "plan_code": 99},
    ):
        monkeypatch.setattr(radar, "_assess",
                            lambda m, s, p, o=outcome: o)
        with pytest.raises(radar.RadarError):
            radar.assess_file(signal)
    # series short path reads outcome directly
    monkeypatch.setattr(radar, "_assess", lambda m, s, p: "garbage")
    with pytest.raises(radar.RadarError):
        radar.assess_series({"id": "1", "space_id": "s1", "kind": "price",
                             "label": "x", "values": [1],
                             "favorable": "down"})
    # goal converted verdict garbage skipped, not mislabelled stalled
    monkeypatch.setattr(
        radar, "_assess",
        lambda m, s, p: {"converted": [
            {"index": 0, "verdict_code": "false"},
            {"index": 0, "verdict_code": True},
            {"index": 0, "verdict_code": 99}]})
    assert radar.goal_findings(
        [{"goal_id": "g1", "space_id": "s1", "verdict": "overdue"}]) == []
