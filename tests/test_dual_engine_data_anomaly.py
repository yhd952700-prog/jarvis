"""Dual-engine 216A: data anomaly judgement TS sole authority."""
from __future__ import annotations

import json

import pytest

from src.data_ops.anomaly_rules import AnomalyError, evaluate
from src.dual_engine.data_anomaly_judgement import (
    build_request,
    envelope_space_id,
)


def test_contract_shape():
    request = build_request("evaluate", "sp1", {"phase": "space"})
    assert request["method"] == "evaluate"
    assert request["space_id"] == "sp1"
    assert envelope_space_id("") == "global_legacy"
    assert envelope_space_id(" sp1 ") == "sp1"


def test_threshold_fire_and_cooldown(tmp_path):
    path = tmp_path / "alerts.json"
    fired = evaluate(
        space_id="sp1",
        rules=[{"metric": "cpu", "op": ">", "threshold": 90,
                "cooldown_s": 60}],
        series={"cpu": [10, 95]}, now=1000.0, path=path)
    assert len(fired) == 1
    assert fired[0]["metric"] == "cpu"
    assert fired[0]["value"] == 95.0
    assert fired[0]["external_send"] is False
    again = evaluate(
        space_id="sp1",
        rules=[{"metric": "cpu", "op": ">", "threshold": 90,
                "cooldown_s": 60}],
        series={"cpu": [99]}, now=1030.0, path=path)
    assert again == []
    later = evaluate(
        space_id="sp1",
        rules=[{"metric": "cpu", "op": ">", "threshold": 90,
                "cooldown_s": 60}],
        series={"cpu": [99]}, now=1060.0, path=path)
    assert len(later) == 1
    state = json.loads(path.read_text(encoding="utf-8"))
    assert list(state["last_fired"].values()) == [1060.0]


def test_zscore_and_nonfinite_filtering(tmp_path):
    path = tmp_path / "alerts.json"
    fired = evaluate(
        space_id="sp1",
        rules=[{"metric": "m", "op": "zscore", "threshold": 1.0}],
        series={"m": [1, 1, 1, float("inf"), 10]},
        now=5.0, path=path)
    assert len(fired) == 1
    assert fired[0]["value"] == 10.0


def test_gates_fail_closed(tmp_path):
    path = tmp_path / "alerts.json"
    with pytest.raises(AnomalyError):
        evaluate(space_id=" ", rules=[], series={}, path=path)
    with pytest.raises(AnomalyError):
        evaluate(space_id="sp1",
                 rules=[{"metric": "m", "op": "!=", "threshold": 1}],
                 series={}, path=path)
    with pytest.raises(AnomalyError):
        evaluate(space_id="sp1",
                 rules=[{"metric": "m", "op": ">", "threshold": 1}],
                 series={"m": [True]}, path=path)
    with pytest.raises(AnomalyError):
        evaluate(space_id="sp1",
                 rules=[{"metric": "m", "op": ">",
                         "threshold": float("inf")}],
                 series={}, path=path)
