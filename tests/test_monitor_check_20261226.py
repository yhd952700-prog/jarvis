"""Monitor-check 20261226 guards: opinion + mlops monitoring shapes."""
from __future__ import annotations

import json
import math

import pytest

from src.ai import opinion_monitor as om
from src.mlops.monitoring import (
    DriftResult,
    DriftSeverity,
    DriftType,
    MlopsAlertLevel,
    ModelMonitor,
    MonitoringAlert,
    chi_square_test,
    ks_test_statistic,
    psi,
    wasserstein_distance,
)


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.opinion_monitor_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def test_opinion_container_space_never_repr_identity(tmp_path):
    path = tmp_path / "o.json"
    with pytest.raises(om.OpinionError):
        om.add_rule(space_id={"token": "SECRET"}, name="x",
                    keywords=["a"], path=path)
    assert not path.exists()
    with pytest.raises(om.OpinionError):
        om.list_rules(space_id=["s"], path=path)
    with pytest.raises(om.OpinionError):
        om.list_rules(space_id="s", path={"x": 1})


def test_opinion_stored_bad_rows_skipped_not_crash(tmp_path):
    path = tmp_path / "o.json"
    path.write_text(json.dumps({"rules": [
        {"id": "1", "space_id": "s", "name": {"token": "S"},
         "keywords": "abc"},
        "junk",
        {"id": "2", "space_id": "s", "name": "ok", "keywords": ["k"]},
        {"id": "3", "space_id": "other", "name": "x", "keywords": ["k"]},
    ]}), encoding="utf-8")
    rows = om.list_rules(space_id="s", path=path)
    assert [r["id"] for r in rows] == ["2"]
    assert "SECRET" not in json.dumps(rows)
    assert om.delete_rule("2", space_id="s", path=path) is True
    # Bad stored rows are preserved untouched, not rewritten away.
    kept = json.loads(path.read_text(encoding="utf-8"))["rules"]
    assert "junk" in kept
    assert [r.get("id") for r in kept if isinstance(r, dict)] == ["1", "3"]


def test_opinion_surge_and_analyze_garbage_judged():
    with pytest.raises(om.OpinionError):
        om.surge({"x": 1}, 1)
    with pytest.raises(om.OpinionError):
        om.surge("10", 1)
    with pytest.raises(om.OpinionError):
        om.surge(True, 0)
    with pytest.raises(om.OpinionError):
        om.surge(10, 1, factor=float("nan"))
    out = om.analyze_entries(
        [{"title": "good k", "link": {"token": "S"},
          "fetched_at": ["x"]}], keywords=["k"])
    assert out["hits"][0]["link"] is None
    assert out["hits"][0]["fetched_at"] is None
    with pytest.raises(om.OpinionError):
        om.sentiment("good \ud800")


def test_opinion_keyword_length_bounded(tmp_path):
    rule = om.add_rule(space_id="s", name="x",
                       keywords=["k" * 100000], path=tmp_path / "o.json")
    assert len(rule["keywords"][0]) <= 200


def test_mlops_stats_garbage_neutral():
    assert ks_test_statistic("123", "124") == (0.0, 1.0)
    stat, p = ks_test_statistic([1, "a", float("nan"), True], [1, 2])
    assert math.isfinite(stat) and math.isfinite(p)
    assert psi([float("nan"), -5], [1, 1]) == 0.0
    assert psi({"a": 1}, [1]) == 0.0
    assert math.isfinite(wasserstein_distance([1, None], [1, 2]))
    assert chi_square_test([float("nan")], [1]) == (0.0, 1.0)
    assert chi_square_test([1, -5], [1, 1]) == (0.0, 1.0)


def test_mlops_baseline_garbage_judged():
    m = ModelMonitor("m")
    m.set_baseline(
        input_features={("x",): [1, 2], "f": [0, 1, "a", float("nan")]},
        outputs="123", metrics={"acc": "bad", "x": float("inf"),
                                 "ok": 0.5})
    assert list(m._baseline_inputs) == ["f"]
    assert m._baseline_inputs["f"] == [0.0, 1.0]
    assert m._baseline_outputs == []
    assert m._baseline_metrics == {"ok": 0.5}
    for i in range(5):
        m.record_prediction({"f": 10 + i}, 10 + i)
    assert m.detect_data_drift()
    assert m.detect_prediction_drift().severity == DriftSeverity.NONE


def test_mlops_result_alert_shapes_judged():
    d = DriftResult(drift_type="banana", severity="false",
                    feature_name={"token": "S"}, metric=float("nan"),
                    details={"api_key": "S", "ks": 0.5})
    assert d.drift_type == DriftType.DATA_DRIFT
    assert d.severity == DriftSeverity.NONE
    assert d.feature_name == ""
    assert d.metric == 0.0
    assert d.details["api_key"] != "S"
    a = MonitoringAlert(level="banana", title={"token": "S"},
                        acknowledged="false",
                        metadata={"api_key": "S"})
    assert a.level == MlopsAlertLevel.INFO
    assert a.title == ""
    assert a.acknowledged is False
    assert a.metadata["api_key"] != "S"


def test_mlops_detect_alert_stats_tampered_no_crash():
    m = ModelMonitor("m")
    for i in range(15):
        m.record_metric("acc", 0.9 + i * 0.001)
    assert m.detect_performance_drift({"x": 1}).severity \
        == DriftSeverity.NONE
    assert m.detect_anomalies("acc", float("nan"),
                              threshold="x") is False
    assert m.detect_anomalies({"x": 1}, 1.0) is False
    assert m.get_alerts(level={"x": 1}, acknowledged="false") == []
    m._alerts.append(MonitoringAlert(alert_id="a1"))
    acked = m.acknowledge_alert("a1", acknowledged_by={"token": "S"})
    assert acked.acknowledged_by == ""
    m._alerts = "junk"
    m._current_inputs = "junk"
    stats = m.get_stats()
    assert stats["total_alerts"] == 0
    assert math.isfinite(stats["error_rate"])
