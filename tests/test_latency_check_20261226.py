import math
import pytest
from src.mlops.monitoring import ModelMonitor, SLAConfig

def test_latency_garbage_never_poisons_avg():
    m = ModelMonitor({"token": "x"})
    assert m.get_stats()["model_id"] == "unknown"
    for bad in [float("nan"), float("inf"), -5, "100", True, {"t": 1}, None]:
        m.record_prediction({"a": 1}, 1.0, latency_ms=bad)
    m.record_prediction({"a": 1}, 1.0, latency_ms=100.0)
    m.record_prediction({"a": 1}, 1.0)  # no observation, must not dilute
    s = m.get_stats()
    assert s["avg_latency_ms"] == 100.0 and math.isfinite(s["avg_latency_ms"])

def test_record_prediction_shapes_fail_closed_no_partial():
    m = ModelMonitor("m", window_size="x")
    m.record_prediction({"a": 1, "b": float("nan"), "c": "y"}, float("inf"),
                        ground_truth=float("nan"), is_error="false")
    s = m.get_stats()
    assert s["error_count"] == 0 and s["predictions_recorded"] == 1
    assert list(m._current_outputs) == []
    assert list(m._current_inputs["a"]) == [1.0]
    with pytest.raises(TypeError):
        m.record_prediction([1], 1.0)
    assert m.get_stats()["predictions_recorded"] == 1
    ModelMonitor("m", window_size=-1).record_prediction({"a": 1}, 1.0)

def test_latency_sla_lower_is_better():
    m = ModelMonitor("m")
    m.add_sla(SLAConfig(sla_id="s", metric="latency_ms", target=100, threshold=200))
    for v in (50, 150, 250):
        m.record_metric("latency_ms", v)
    r = m.evaluate_sla("s")
    assert r.status == "breached" and r.compliance_ratio == pytest.approx(1/3)
    m.record_metric("latency_ms", 80)
    assert m.evaluate_sla("s").status == "met"
    m.record_metric("latency_ms", 150)
    assert m.evaluate_sla("s").status == "warning"

def test_accuracy_sla_higher_is_better_unchanged():
    m = ModelMonitor("m")
    m.add_sla(SLAConfig(sla_id="a", metric="accuracy", target=0.85, threshold=0.7))
    m.record_metric("accuracy", 0.9)
    assert m.evaluate_sla("a").status == "met"

def test_metric_and_sla_garbage():
    m = ModelMonitor("m")
    with pytest.raises((TypeError, ValueError)):
        m.record_metric({"t": 1}, 1.0)
    with pytest.raises((TypeError, ValueError)):
        m.record_metric("x", float("nan"))
    m.record_metric("x", 1.0, timestamp={"t": 1})
    assert isinstance(m._metric_history["x"][0][0], str)
    with pytest.raises(TypeError):
        m.add_sla("nope")
    sla = SLAConfig(sla_id={"token": 1}, metric="y", target=float("nan"))
    assert isinstance(sla.sla_id, str) and "token" not in sla.sla_id
    m.add_sla(sla)
    assert m.evaluate_sla({"x": 1}) is None
    r = m.evaluate_sla(sla.sla_id)
    assert r.status == "no_data" and math.isfinite(r.target)

def test_tampered_state_stats_and_sla_finite():
    m = ModelMonitor("m")
    m.record_prediction({}, 1.0, latency_ms=10)
    m._latency_sum = float("nan"); m._prediction_count = "x"; m._error_count = -3
    s = m.get_stats()
    assert math.isfinite(s["avg_latency_ms"]) and math.isfinite(s["error_rate"])
    m.add_sla(SLAConfig(sla_id="s", metric="latency_ms", target=100, threshold=200))
    m._metric_history["latency_ms"] = [("t", float("nan")), ("t", {"x": 1}), ("t", 50)]
    r = m.evaluate_sla("s")
    assert r.current_value == 50 and r.status == "met" and r.compliance_ratio == 1.0
