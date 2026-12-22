"""Radar ingest validation: TS sole authority (dual156 A)."""
from __future__ import annotations

import pytest

from src.ai import opportunity_radar as radar
from src.dual_engine import radar_ingest as contract


def test_contract_methods_and_envelope():
    assert frozenset({"validate", "require_space"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp-a ") == "sp-a"


def test_valid_signals_through_core(tmp_path):
    path = tmp_path / "radar.json"
    series = radar.ingest_signal(
        space_id="sp-a", kind="price", label="  甲价  ",
        values=[1, 2.5, 3], favorable="up", path=path)
    assert series["label"] == "甲价"
    assert series["values"] == [1.0, 2.5, 3.0]
    sched = radar.ingest_signal(
        space_id="sp-a", kind="schedule", label="日程",
        intervals=[{"label": "会", "start": "2026-12-22T09:00:00",
                    "end": "2026-12-22T10:00:00"}],
        path=path)
    assert sched["intervals"][0]["label"] == "会"
    assert sched["intervals"][0]["_end_ts"] > \
        sched["intervals"][0]["_start_ts"]
    task = radar.ingest_signal(
        space_id="sp-a", kind="task", label="任务", path=path)
    assert "values" not in task
    assert "intervals" not in task


def test_rejections_through_core(tmp_path):
    path = tmp_path / "radar.json"
    cases = [
        (dict(space_id="", kind="price", label="x", values=[1]),
         "space_id"),
        (dict(space_id="sp-a", kind="nope", label="x"), "未知信号种类"),
        (dict(space_id="sp-a", kind="price", label="  ", values=[1]),
         "label"),
        (dict(space_id="sp-a", kind="price", label="x", values=[1],
              favorable="sideways"), "favorable"),
        (dict(space_id="sp-a", kind="price", label="x", values=[]),
         "values"),
        (dict(space_id="sp-a", kind="inventory", label="x",
              values=[1] * 501), "上限"),
        (dict(space_id="sp-a", kind="price", label="x",
              values=["bad"]), "样本非法"),
        (dict(space_id="sp-a", kind="schedule", label="x",
              intervals=[]), "intervals"),
        (dict(space_id="sp-a", kind="schedule", label="x",
              intervals=["nope"]), "对象"),
        (dict(space_id="sp-a", kind="schedule", label="x",
              intervals=[{"start": "bad", "end": "bad"}]), "时间非法"),
        (dict(space_id="sp-a", kind="schedule", label="x",
              intervals=[{"start": "2026-12-22T10:00:00",
                          "end": "2026-12-22T09:00:00"}]), "晚于"),
        (dict(space_id="sp-a", kind="file", label="x", file_path=" "),
         "file_path"),
    ]
    for kwargs, fragment in cases:
        with pytest.raises(radar.RadarError) as caught:
            radar.ingest_signal(path=path, **kwargs)
        assert fragment in str(caught.value)


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def boom(*args, **kwargs):
        raise contract.RadarIngestContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.RadarIngestContractError):
        radar.ingest_signal(
            space_id="sp-a", kind="task", label="x",
            path=tmp_path / "radar.json")
